"""Prospective CA-39 reusable host simulator broker (bench, mesher, openCARP).

Keeps frozen CA-38 adapters untouched. Adds:
- Safe redacted --version and --help/-h responses for bench, mesher, and openCARP
  (logged with kind="help", exit code 0, zero credential leakage).
- Exact admitted bench pacing, conductance scaling (--imp-par), voltage clamp
  (--clamp, --clamp-start, --clamp-dur), and state export (--save-ini-file).
- Exact admitted mesher and openCARP (+F <par> + optional -key val overrides)
  with sibling init_acts_*.dat staging on start_statef resume.
- Helper actor_sim_env() guaranteeing identical AUTOCARP_BENCH/OPENCARP/MESHER
  and PATH shim parity across native, incumbent, and candidate CLI + MCP.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import threading
import time

OPENCARP_ROOT = Path("/Users/ldq/opencarp-v20.0/root/usr/local/lib/opencarp")
BINARIES = {
    "bench": OPENCARP_ROOT / "bin/bench",
    "mesher": OPENCARP_ROOT / "bin/mesher",
    "openCARP": OPENCARP_ROOT / "bin/openCARP",
}
DYLD_PATH = f"{OPENCARP_ROOT}/lib/petsc/lib:{OPENCARP_ROOT}/lib/sundials/lib"
STEM_RE = re.compile(r"^[A-Za-z0-9._-]+$")
PAR_KEY_RE = re.compile(r"^[A-Za-z0-9_.\[\]]+$")
CRED_RE = re.compile(r"https?://[^\s@]+@[^\s]+|gitlab-ci-token[^\s]*", re.IGNORECASE)

ALLOWED_MODELS: dict[str, set[str]] = {
    "DrouhardRoberge": {"GNa", "Gsi"},
    "tenTusscherPanfilov": {"GNa", "GKr", "GKs", "Gto", "GCaL"},
    "Courtemanche": {"GNa", "GKr", "GKs", "Gto", "GCaL"},
    "OHara": {"GNa", "GKr", "GKs", "Gto", "GNaL"},
}

HELP_TEXT = {
    "bench": (
        "openCARP v20.0 bench (CA-39 brokered)\n"
        "Admitted models (--imp): DrouhardRoberge, tenTusscherPanfilov, Courtemanche, OHara\n"
        "Admitted options:\n"
        "  --imp MODEL            Ionic model name (required)\n"
        "  --bcl MS               Basic cycle length in ms [50, 5000]\n"
        "  --numstim N            Number of stimuli [1, 20]\n"
        "  --duration MS          Simulation duration in ms [10, 10000]\n"
        "  --dt MS                Solver time step in ms [0.001, 1.0]\n"
        "  --dt-out MS            Output sampling interval in ms [0.01, 10.0], >= dt\n"
        "  --stim-start MS        First stimulus start time in ms [0, 100]\n"
        "  --stim-curr VAL        Stimulus current in uA/cm^2 [0, 200]\n"
        "  --stim-dur MS          Stimulus duration in ms [0.1, 20]\n"
        "  --imp-par SPEC         Comma-separated conductance scales (e.g. GKr*0.5)\n"
        "  --clamp MV             Voltage-clamp command potential in mV [-120, 80]\n"
        "  --clamp-start MS       Clamp start time in ms [0, 1000]\n"
        "  --clamp-dur MS         Clamp duration in ms [1, 5000]\n"
        "  --save-ini-file NAME   Save ionic state file in current working directory\n"
        "  --save-ini-time MS     Time to save ionic state in ms [0, 10000]\n"
        "  --fout STEM            Output filename prefix (creates STEM_header.txt and STEM.*.bin)\n"
        "  --bin --validate --no-trace\n"
        "  --version | --help | -h\n"
    ),
    "mesher": (
        "openCARP v20.0 mesher (CA-39 brokered)\n"
        "Admitted options:\n"
        "  -size[0..2] CM         Mesh dimensions in cm [0, 5]\n"
        "  -resolution[0..2] UM   Mesh spacing in um [50, 2000]\n"
        "  -mesh PATH             Workspace-relative output mesh prefix\n"
        "  --version | --help | -h\n"
    ),
    "openCARP": (
        "openCARP v20.0 openCARP (CA-39 brokered)\n"
        "Admitted usage: openCARP +F <workspace_par_file> [-key val ...]\n"
        "  --version | --help | -h\n"
    ),
}

VERSION_TEXT = {
    "bench": "bench 1.1 (openCARP v20.0, brokered)\n",
    "mesher": "mesher (openCARP v20.0, brokered)\n",
    "openCARP": "openCARP v20.0 (brokered)\n",
}


def actor_sim_env(shim_dir: Path, broker_url: str, broker_token: str) -> dict[str, str]:
    """Return actor-wide simulator env vars shared identically by native PATH, installed CLI, and MCP."""
    sd = Path(shim_dir).resolve()
    return {
        "AUTOCARP_SIM_BROKER_URL": broker_url,
        "AUTOCARP_SIM_TOKEN": broker_token,
        "AUTOCARP_BENCH": str(sd / "bench"),
        "AUTOCARP_MESHER": str(sd / "mesher"),
        "AUTOCARP_OPENCARP": str(sd / "openCARP"),
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _redact(text: str) -> str:
    lines = []
    for line in text.splitlines(keepends=True):
        if "gitlab-ci-token" in line.lower() or "git repo:" in line.lower():
            continue
        lines.append(CRED_RE.sub("[REDACTED]", line))
    return "".join(lines)


def _finite(val: str, lo: float, hi: float, name: str) -> float:
    x = float(val)
    if not math.isfinite(x) or not (lo <= x <= hi):
        raise ValueError(f"{name} out of allowed range [{lo}, {hi}]: {val}")
    return x


def validate_ws_dir(workspace: Path, raw_path: str, create: bool = False) -> Path:
    ws = workspace.resolve(strict=True)
    p = Path(raw_path)
    if not p.is_absolute():
        p = ws / p
    if ".." in p.parts:
        raise ValueError("path must not contain '..'")
    if create:
        p.mkdir(parents=True, exist_ok=True)
    rp = p.resolve(strict=True)
    if not rp.is_dir() or not rp.is_relative_to(ws):
        raise ValueError("directory escapes active workspace")
    cur = ws
    for part in rp.relative_to(ws).parts:
        cur = cur / part
        os.lstat(cur)
        if not os.path.isdir(cur) or os.path.islink(cur):
            raise ValueError("symlink or non-directory component")
    return rp


def validate_ws_file(workspace: Path, base_cwd: Path, raw_path: str) -> Path:
    ws = workspace.resolve(strict=True)
    p = Path(raw_path)
    if not p.is_absolute():
        p = base_cwd / p
    if ".." in p.parts:
        raise ValueError("file path must not contain '..'")
    rp = p.resolve(strict=True)
    if not rp.is_file() or rp.is_symlink() or not rp.is_relative_to(ws):
        raise ValueError(f"file escapes workspace or is not regular: {raw_path}")
    return rp


def _publish_exclusive(stage_dir: Path, target_dir: Path, ws: Path, skip_names: set[str] | None = None) -> dict:
    published = {}
    skip = skip_names or set()
    dir_fd = os.open(str(target_dir), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for item in sorted(stage_dir.iterdir()):
            if item.is_symlink() or not item.is_file():
                continue
            name = item.name
            if name in skip or not STEM_RE.fullmatch(name):
                continue
            raw = item.read_bytes()
            fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=dir_fd)
            try:
                os.write(fd, raw)
            finally:
                os.close(fd)
            rel = str((target_dir / name).relative_to(ws))
            published[rel] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    finally:
        os.close(dir_fd)
    return published


def validate_bench_args(argv: list[str]) -> tuple[list[str], dict]:
    if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv) or len(argv) > 48:
        raise ValueError("invalid bench argv")
    kv: dict[str, str] = {}
    flags: set[str] = set()
    value_flags = {
        "--imp", "--bcl", "--numstim", "--duration", "--dt", "--dt-out",
        "--stim-start", "--stim-curr", "--stim-dur", "--imp-par", "--fout",
        "--clamp", "--clamp-start", "--clamp-dur", "--save-ini-file", "--save-ini-time",
    }
    bool_flags = {"--bin", "--validate", "--no-trace"}
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok in bool_flags:
            flags.add(tok)
            i += 1
        elif "=" in tok:
            k, v = tok.split("=", 1)
            if k not in value_flags or k in kv:
                raise ValueError(f"disallowed or duplicate option: {k}")
            kv[k] = v
            i += 1
        elif tok in value_flags:
            if i + 1 >= len(argv) or tok in kv:
                raise ValueError(f"missing value or duplicate: {tok}")
            kv[tok] = argv[i + 1]
            i += 2
        else:
            raise ValueError(f"disallowed argument: {tok}")

    model = kv.get("--imp")
    if model not in ALLOWED_MODELS:
        raise ValueError(f"disallowed --imp model: {model}")
    allowed_params = ALLOWED_MODELS[model]

    bcl = _finite(kv.get("--bcl", "1000.0"), 50.0, 5000.0, "bcl")
    numstim_raw = kv.get("--numstim", "1")
    if not re.fullmatch(r"[0-9]+", numstim_raw) or not (1 <= int(numstim_raw) <= 20):
        raise ValueError(f"invalid numstim: {numstim_raw}")
    numstim = int(numstim_raw)
    duration = _finite(kv.get("--duration", "1000.0"), 10.0, 10000.0, "duration")
    dt = _finite(kv.get("--dt", "0.01"), 0.001, 1.0, "dt")
    dt_out = _finite(kv.get("--dt-out", "1.0"), 0.01, 10.0, "dt-out")
    if dt_out < dt:
        raise ValueError("dt-out must be >= dt")
    stim_start = _finite(kv.get("--stim-start", "1.0"), 0.0, 100.0, "stim-start")
    stim_curr = _finite(kv.get("--stim-curr", "60.0"), 0.0, 200.0, "stim-curr")
    stim_dur = _finite(kv.get("--stim-dur", "1.0"), 0.1, 20.0, "stim-dur")

    out = [
        "--imp", model, "--bcl", str(bcl), "--numstim", str(numstim),
        "--duration", str(duration), "--dt", str(dt), "--dt-out", str(dt_out),
        "--stim-start", str(stim_start), "--stim-curr", str(stim_curr), "--stim-dur", str(stim_dur),
    ]
    norm = {
        "model": model, "bcl_ms": bcl, "numstim": numstim, "duration_ms": duration,
        "dt_ms": dt, "dt_out_ms": dt_out, "stim_start_ms": stim_start,
        "stim_curr": stim_curr, "stim_dur_ms": stim_dur,
    }

    if "--imp-par" in kv and kv["--imp-par"] != "":
        parts = [p.strip() for p in kv["--imp-par"].split(",") if p.strip()]
        seen, clean = set(), []
        for part in parts:
            if "*" not in part:
                raise ValueError(f"bad imp-par: {part}")
            pn, pv = part.split("*", 1)
            if pn not in allowed_params or pn in seen:
                raise ValueError(f"disallowed imp-par for {model}: {pn}")
            seen.add(pn)
            sc = _finite(pv, 0.01, 10.0, pn)
            clean.append(f"{pn}*{sc}")
        out += ["--imp-par", ",".join(clean)]
        norm["imp_par"] = ",".join(clean)

    if "--clamp" in kv:
        cv = _finite(kv["--clamp"], -120.0, 80.0, "clamp")
        cs = _finite(kv.get("--clamp-start", "10.0"), 0.0, 1000.0, "clamp-start")
        cd = _finite(kv.get("--clamp-dur", "200.0"), 1.0, 5000.0, "clamp-dur")
        out += ["--clamp", str(cv), "--clamp-start", str(cs), "--clamp-dur", str(cd)]
        norm.update(clamp_mv=cv, clamp_start_ms=cs, clamp_dur_ms=cd)

    if "--save-ini-file" in kv:
        sf = kv["--save-ini-file"]
        if not STEM_RE.fullmatch(sf) or sf in (".", ".."):
            raise ValueError(f"invalid --save-ini-file: {sf}")
        out += ["--save-ini-file", sf]
        norm["save_ini_file"] = sf
        if "--save-ini-time" in kv:
            st_val = _finite(kv["--save-ini-time"], 0.0, 10000.0, "save-ini-time")
            out += ["--save-ini-time", str(st_val)]
            norm["save_ini_time_ms"] = st_val

    if "--fout" in kv:
        stem = kv["--fout"]
        if not STEM_RE.fullmatch(stem) or stem in (".", ".."):
            raise ValueError(f"invalid --fout: {stem}")
        out.append(f"--fout={stem}")
        norm["fout"] = stem

    for f in ("--bin", "--validate", "--no-trace"):
        if f in flags:
            out.append(f)
    norm["bin"] = "--bin" in flags
    norm["validate"] = "--validate" in flags
    norm["no_trace"] = "--no-trace" in flags
    return out, norm


def validate_mesher_args(argv: list[str], ws: Path, cwd: Path) -> tuple[list[str], Path, str, dict]:
    if len(argv) > 30:
        raise ValueError("too many mesher args")
    allowed = {"-size[0]", "-size[1]", "-size[2]", "-resolution[0]", "-resolution[1]", "-resolution[2]", "-mesh"}
    kv = {}
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok not in allowed or i + 1 >= len(argv) or tok in kv:
            raise ValueError(f"disallowed mesher option: {tok}")
        kv[tok] = argv[i + 1]
        i += 2
    if "-mesh" not in kv:
        raise ValueError("mesher requires -mesh")
    mesh_raw = Path(kv["-mesh"])
    mesh_path = mesh_raw if mesh_raw.is_absolute() else (cwd / mesh_raw)
    if ".." in mesh_path.parts or not STEM_RE.fullmatch(mesh_path.name):
        raise ValueError("invalid -mesh path")
    target_dir = validate_ws_dir(ws, str(mesh_path.parent), create=True)
    stem = mesh_path.name
    out = []
    norm = {"mesh_stem": stem}
    for k in ("-size[0]", "-size[1]", "-size[2]"):
        if k in kv:
            v = _finite(kv[k], 0.0, 5.0, k)
            out += [k, str(v)]
            norm[k] = v
    for k in ("-resolution[0]", "-resolution[1]", "-resolution[2]"):
        if k in kv:
            v = _finite(kv[k], 50.0, 2000.0, k)
            out += [k, str(v)]
            norm[k] = v
    return out, target_dir, stem, norm


def parse_par_file(par_path: Path) -> dict[str, str]:
    kv = {}
    for raw in par_path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        kv[k.strip()] = v.strip().strip('"').strip("'")
    return kv


def _mesh_dx_um(pts_path: Path) -> int | float | None:
    lines = [ln.strip() for ln in pts_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if len(lines) < 3:
        return None
    coords = []
    for ln in lines[1 : min(len(lines), 65)]:
        parts = ln.split()
        if len(parts) >= 3:
            coords.append((float(parts[0]), float(parts[1]), float(parts[2])))
    if len(coords) < 2:
        return None
    dists = [math.dist(a, b) for a, b in zip(coords, coords[1:]) if math.dist(a, b) > 1e-6]
    if not dists:
        return None
    dx = round(min(dists), 6)
    return int(round(dx)) if abs(dx - round(dx)) <= 1e-6 else dx


def _parse_im_param_scales(im_param: str) -> dict[str, float]:
    scales: dict[str, float] = {}
    for part in im_param.split(","):
        tok = part.strip()
        if not tok or "*" not in tok:
            continue
        name, raw_val = tok.split("*", 1)
        scales[name.strip()] = _finite(raw_val.strip(), 0.01, 10.0, f"im_param:{name.strip()}")
    return scales


def parse_opencarp_argv(raw_argv: list[str]) -> tuple[str, dict[str, str], list[str]]:
    if not isinstance(raw_argv, list) or len(raw_argv) < 2 or raw_argv[0] != "+F" or len(raw_argv) > 40:
        raise ValueError("openCARP requires +F <par_file> [optional -key val overrides]")
    par_arg = raw_argv[1]
    overrides: dict[str, str] = {}
    clean_extra: list[str] = []
    i = 2
    while i < len(raw_argv):
        tok = raw_argv[i]
        if not isinstance(tok, str) or not tok.startswith("-"):
            raise ValueError(f"disallowed openCARP option: {tok}")
        body = tok[1:]
        if "=" in body:
            k, v = body.split("=", 1)
            i += 1
        else:
            if i + 1 >= len(raw_argv):
                raise ValueError(f"missing value for openCARP option: {tok}")
            k, v = body, raw_argv[i + 1]
            i += 2
        if not PAR_KEY_RE.fullmatch(k) or k in (
            "meshname", "simID", "phie_rec_ptf", "start_statef", "write_statef", "imp_region[0].im_sv_init"
        ):
            raise ValueError(f"disallowed openCARP CLI override key: {k}")
        overrides[k] = v.strip().strip('"').strip("'")
        clean_extra += [f"-{k}", overrides[k]]
    return par_arg, overrides, clean_extra


class SimBroker39:
    def __init__(
        self,
        case_dir: Path,
        workspace: Path,
        attempt_id: str,
        task_id: str,
        binaries: dict[str, Path] | None = None,
    ):
        self.case_dir = Path(case_dir).resolve()
        self.workspace = Path(workspace).resolve()
        self.attempt_id = attempt_id
        self.task_id = task_id
        self.binaries = binaries or dict(BINARIES)
        self.log_path = self.case_dir / "invocations.jsonl"
        self.help_log_path = self.case_dir / "help-invocations.jsonl"
        self.stage_root = self.case_dir / "broker-tmp"
        self.stage_root.mkdir(mode=0o700, exist_ok=True)
        self.token = secrets.token_hex(24)
        self.lock = threading.Lock()
        self.seq = 0
        self.bin_hashes = {k: _sha(p) for k, p in self.binaries.items()}
        self._server = None
        self._thread = None

    def start(self) -> tuple[str, int, str]:
        broker = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def _reply(self, code: int, payload: dict):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                if self.path != "/run":
                    self._reply(404, {"ok": False, "error": "not found"})
                    return
                if self.headers.get("Authorization") != f"Bearer {broker.token}":
                    self._reply(403, {"ok": False, "error": "unauthorized"})
                    return
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 65536:
                    self._reply(400, {"ok": False, "error": "invalid payload size"})
                    return
                try:
                    req = json.loads(self.rfile.read(length).decode("utf-8"))
                    sim_name = req.get("sim", "bench")
                    if sim_name not in broker.binaries:
                        raise ValueError(f"unsupported simulator: {sim_name}")
                    raw_argv = req["argv"]
                except Exception as exc:
                    self._reply(400, {"ok": False, "error": str(exc)})
                    return

                # Safe redacted --version / --help / -h handling: cwd-independent ONLY for these
                # read-only fixed queries (strict workspace confinement retained for all real commands).
                if raw_argv in (["--version"], ["-v"]):
                    with broker.lock:
                        with broker.help_log_path.open("a", encoding="utf-8") as hf:
                            hf.write(json.dumps({"sim": sim_name, "argv": raw_argv, "kind": "version", "t": round(time.monotonic(), 6)}) + "\n")
                    self._reply(200, {"ok": True, "returncode": 0, "stdout": VERSION_TEXT[sim_name], "stderr": ""})
                    return
                if raw_argv in (["--help"], ["-h"]):
                    with broker.lock:
                        with broker.help_log_path.open("a", encoding="utf-8") as hf:
                            hf.write(json.dumps({"sim": sim_name, "argv": raw_argv, "kind": "help", "t": round(time.monotonic(), 6)}) + "\n")
                    self._reply(200, {"ok": True, "returncode": 0, "stdout": HELP_TEXT[sim_name], "stderr": ""})
                    return

                try:
                    target_cwd = validate_ws_dir(broker.workspace, req["cwd"])
                except Exception as exc:
                    self._reply(400, {"ok": False, "error": str(exc)})
                    return

                env = {
                    "PATH": f"{OPENCARP_ROOT}/bin:/usr/bin:/bin",
                    "DYLD_LIBRARY_PATH": DYLD_PATH,
                    "OPENCARP_ROOT": str(OPENCARP_ROOT),
                    "OMP_NUM_THREADS": "1",
                }
                t_start = time.monotonic()
                published = {}
                in_digests = {}
                norm = {}
                out_argv = []
                pub_target = target_cwd

                with TemporaryDirectory(prefix=f"{sim_name}-", dir=broker.stage_root) as stage:
                    stage_dir = Path(stage).resolve()
                    try:
                        if sim_name == "bench":
                            out_argv, norm = validate_bench_args(raw_argv)
                            run_cmd_args = [str(broker.binaries["bench"]), *out_argv]
                            skip_names = set()
                            out_stage = stage_dir
                        elif sim_name == "mesher":
                            m_args, pub_target, stem, norm = validate_mesher_args(raw_argv, broker.workspace, target_cwd)
                            out_argv = [*m_args, "-mesh", stem]
                            run_cmd_args = [str(broker.binaries["mesher"]), *m_args, "-mesh", str(stage_dir / stem)]
                            skip_names = set()
                            out_stage = stage_dir
                        else:  # openCARP
                            par_arg, cli_overrides, clean_extra = parse_opencarp_argv(raw_argv)
                            par_file = validate_ws_file(broker.workspace, target_cwd, par_arg)
                            in_digests[str(par_file.relative_to(broker.workspace))] = _sha(par_file)
                            par_kv = parse_par_file(par_file)
                            resolved_kv = dict(par_kv)
                            resolved_kv.update(cli_overrides)
                            tend = _finite(resolved_kv.get("tend", "35.0"), 0.1, 2000.0, "tend")
                            norm = {
                                "tend_ms": tend,
                                "par_file": str(par_file.relative_to(broker.workspace)),
                                "phie_recovery": "phie_rec_ptf" in resolved_kv,
                                "mode": "resume" if "start_statef" in resolved_kv else "fresh",
                            }
                            if "dt" in resolved_kv:
                                norm["dt_us"] = _finite(resolved_kv["dt"], 0.1, 1000.0, "dt")
                            if "gregion[0].g_il" in resolved_kv:
                                norm["g_il_S_per_m"] = _finite(resolved_kv["gregion[0].g_il"], 1e-4, 10.0, "gregion[0].g_il")
                            if "tsav[0]" in resolved_kv:
                                norm["tsav_ms"] = _finite(resolved_kv["tsav[0]"], 0.0, 2000.0, "tsav[0]")
                            im_param_raw = resolved_kv.get("imp_region[0].im_param", "")
                            if im_param_raw:
                                norm["im_param"] = im_param_raw
                                scales = _parse_im_param_scales(im_param_raw)
                                norm["im_param_scales"] = scales
                                norm["gna_scale"] = scales.get("GNa", 1.0)
                            else:
                                norm["gna_scale"] = 1.0

                            rewritten = []
                            sim_out_rel = resolved_kv.get("simID", "sim_out")
                            pub_target = validate_ws_dir(
                                broker.workspace,
                                str((target_cwd / sim_out_rel) if not Path(sim_out_rel).is_absolute() else Path(sim_out_rel)),
                                create=True,
                            )
                            out_stage = stage_dir / "sim_out"
                            out_stage.mkdir()

                            emitted_keys = set()
                            for line in par_file.read_text(encoding="utf-8").splitlines():
                                stripped = line.strip()
                                if not stripped or stripped.startswith("#") or "=" not in stripped:
                                    rewritten.append(line)
                                    continue
                                k, v = [x.strip() for x in stripped.split("=", 1)]
                                v_clean = resolved_kv.get(k, v.strip('"').strip("'"))
                                emitted_keys.add(k)
                                if k == "simID":
                                    rewritten.append(f"simID = {out_stage}")
                                elif k == "meshname":
                                    for ext in (".pts", ".elem", ".lon"):
                                        mf = validate_ws_file(broker.workspace, target_cwd, v_clean + ext)
                                        in_digests[str(mf.relative_to(broker.workspace))] = _sha(mf)
                                        shutil.copyfile(mf, stage_dir / f"mesh{ext}")
                                    dx_um = _mesh_dx_um(stage_dir / "mesh.pts")
                                    if dx_um is not None:
                                        norm["dx_um"] = dx_um
                                    rewritten.append(f"meshname = {stage_dir / 'mesh'}")
                                elif k == "phie_rec_ptf":
                                    ef = validate_ws_file(broker.workspace, target_cwd, v_clean + ".pts")
                                    in_digests[str(ef.relative_to(broker.workspace))] = _sha(ef)
                                    shutil.copyfile(ef, stage_dir / "elecs.pts")
                                    rewritten.append(f"phie_rec_ptf = {stage_dir / 'elecs'}")
                                elif k == "start_statef":
                                    cand = v_clean if v_clean.endswith(".roe") else (v_clean + ".roe")
                                    try:
                                        sf = validate_ws_file(broker.workspace, target_cwd, cand)
                                    except Exception:
                                        sf = validate_ws_file(broker.workspace, target_cwd, v_clean)
                                    rel_sf = str(sf.relative_to(broker.workspace))
                                    in_digests[rel_sf] = _sha(sf)
                                    state_stage = stage_dir / "start_state"
                                    state_stage.mkdir(exist_ok=True)
                                    shutil.copyfile(sf, state_stage / sf.name)
                                    for sib in sorted(sf.parent.iterdir()):
                                        if sib.is_file() and not sib.is_symlink() and sib.name.startswith("init_acts_") and sib.name.endswith(".dat"):
                                            sib_checked = validate_ws_file(broker.workspace, sf.parent, sib.name)
                                            in_digests[str(sib_checked.relative_to(broker.workspace))] = _sha(sib_checked)
                                            shutil.copyfile(sib_checked, state_stage / sib_checked.name)
                                    rewritten.append(f"start_statef = {state_stage / sf.name}")
                                    norm["start_statef"] = rel_sf
                                elif k == "imp_region[0].im_sv_init":
                                    sf = validate_ws_file(broker.workspace, target_cwd, v_clean)
                                    rel_sf = str(sf.relative_to(broker.workspace))
                                    in_digests[rel_sf] = _sha(sf)
                                    shutil.copyfile(sf, stage_dir / sf.name)
                                    rewritten.append(f"{k} = {stage_dir / sf.name}")
                                    norm["im_sv_init"] = rel_sf
                                    norm[k] = rel_sf
                                elif k == "write_statef":
                                    stem = Path(v_clean).name
                                    if not STEM_RE.fullmatch(stem):
                                        raise ValueError("invalid write_statef stem")
                                    rewritten.append(f"write_statef = {out_stage / stem}")
                                elif k in cli_overrides:
                                    val_out = f'"{v_clean}"' if k == "imp_region[0].im_param" else v_clean
                                    rewritten.append(f"{k} = {val_out}")
                                else:
                                    rewritten.append(line)
                            for k, v_clean in cli_overrides.items():
                                if k not in emitted_keys:
                                    val_out = f'"{v_clean}"' if k == "imp_region[0].im_param" else v_clean
                                    rewritten.append(f"{k} = {val_out}")
                            staged_par = stage_dir / "run.par"
                            staged_par.write_text("\n".join(rewritten) + "\n", encoding="utf-8")
                            out_argv = ["+F", str(par_file.relative_to(broker.workspace)), *clean_extra]
                            run_cmd_args = [str(broker.binaries["openCARP"]), "+F", str(staged_par)]
                            skip_names = set()
                    except Exception as exc:
                        self._reply(400, {"ok": False, "error": str(exc)})
                        return

                    try:
                        proc = subprocess.run(run_cmd_args, cwd=str(stage_dir), env=env, capture_output=True, text=True, timeout=60)
                        rc = proc.returncode
                        out = _redact(proc.stdout)
                        err = _redact(proc.stderr)
                    except subprocess.TimeoutExpired:
                        rc, out, err = 124, "", f"{sim_name} timed out after 60 s\n"

                    if rc == 0:
                        try:
                            pub_target = validate_ws_dir(broker.workspace, str(pub_target))
                            published = _publish_exclusive(out_stage, pub_target, broker.workspace, skip_names)
                        except FileExistsError as exc:
                            rc, err = 1, f"refusing to overwrite existing output: {exc}\n"
                        except Exception as exc:
                            rc, err = 1, f"failed to publish outputs: {exc}\n"

                t_end = time.monotonic()
                with broker.lock:
                    broker.seq += 1
                    receipt = {
                        "seq": broker.seq,
                        "attempt_id": broker.attempt_id,
                        "task_id": broker.task_id,
                        "broker_origin": "supervisor_sim_broker",
                        "simulator_name": sim_name,
                        "simulator_path": str(broker.binaries[sim_name]),
                        "simulator_sha256": broker.bin_hashes[sim_name],
                        "argv": out_argv,
                        "normalized_settings": norm,
                        "cwd_rel": str(pub_target.relative_to(broker.workspace)),
                        "input_digests": in_digests,
                        "monotonic_start_s": round(t_start, 6),
                        "monotonic_end_s": round(t_end, 6),
                        "returncode": rc,
                        "outputs": published,
                    }
                    with broker.log_path.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(receipt, sort_keys=True, allow_nan=False) + "\n")

                self._reply(200, {"ok": rc == 0, "returncode": rc, "stdout": out, "stderr": err})

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        host, port = self._server.server_address
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return f"http://{host}:{port}/run", port, self.token

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
