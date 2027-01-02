"""Public offline controls for CA-39 host_broker.py and Block 1 actor-visible validators."""

import hashlib
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import host_broker as hb


def _load_mod(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_broker_help_and_clamp():
    with tempfile.TemporaryDirectory(prefix="ca39-broker-smoke-") as td:
        root = Path(td)
        cd = root / "case"
        ws = cd / "workspace"
        shims = root / "shims"
        ws.mkdir(parents=True)
        shims.mkdir()

        # Materialize shims using current python interpreter
        tpl = (HERE / "shim_template.py").read_text(encoding="utf-8")
        tpl = f"#!{sys.executable} -B\n" + "\n".join(tpl.splitlines()[1:]) + "\n"
        for name in ("bench", "mesher", "openCARP"):
            sp = shims / name
            sp.write_text(tpl, encoding="utf-8")
            os.chmod(sp, 0o755)

        broker = hb.SimBroker39(cd, ws, attempt_id="ca39-smoke", task_id="public_smoke")
        url, _, tok = broker.start()
        try:
            env = dict(os.environ, **hb.actor_sim_env(shims, url, tok))
            env["PATH"] = f"{shims}:{os.environ.get('PATH', '')}"

            # 1. Safe --version and --help across all 3 simulators (BOTH inside workspace AND from sibling TMPDIR outside workspace)
            ext_tmp = root / "sibling_tmp"
            ext_tmp.mkdir()
            for run_cwd in (ws, ext_tmp):
                for sim in ("bench", "mesher", "openCARP"):
                    rv = subprocess.run([sim, "--version"], cwd=run_cwd, env=env, capture_output=True, text=True, timeout=15)
                    assert rv.returncode == 0 and "openCARP v20.0" in rv.stdout and "gitlab-ci-token" not in rv.stdout.lower()
                    if sim == "bench":
                        assert rv.stdout.startswith("bench 1.1"), rv.stdout
                    rh = subprocess.run([sim, "--help"], cwd=run_cwd, env=env, capture_output=True, text=True, timeout=15)
                    assert rh.returncode == 0 and "Admitted" in rh.stdout and "gitlab-ci-token" not in rh.stdout.lower()
            # Real command from outside workspace must STILL be rejected!
            r_esc = subprocess.run(["bench", "--imp", "tenTusscherPanfilov"], cwd=ext_tmp, env=env, capture_output=True, text=True, timeout=15)
            assert r_esc.returncode != 0
            assert not (cd / "invocations.jsonl").exists(), "help calls must not pollute invocations.jsonl"
            assert len((cd / "help-invocations.jsonl").read_text().splitlines()) == 12

            # 2. Exact admitted voltage clamp step via AUTOCARP_BENCH (identical to PATH bench)
            (ws / "step_m40").mkdir()
            rc = subprocess.run(
                [
                    env["AUTOCARP_BENCH"],
                    "--imp", "tenTusscherPanfilov",
                    "--clamp", "-40.0",
                    "--clamp-start", "10.0",
                    "--clamp-dur", "100.0",
                    "--duration", "120.0",
                    "--dt", "0.01",
                    "--dt-out", "0.1",
                    "--stim-curr", "0.0",
                    "--bin", "--validate", "--no-trace", "--fout=clamp",
                ],
                cwd=ws / "step_m40",
                env=env,
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert rc.returncode == 0, rc.stderr
            for fn in ("clamp_header.txt", "clamp.t.bin", "clamp.Vm.bin", "clamp.Iion.bin"):
                assert (ws / "step_m40" / fn).is_file() and (ws / "step_m40" / fn).stat().st_size > 0
            invs = [json.loads(l) for l in (cd / "invocations.jsonl").read_text().splitlines()]
            assert len(invs) == 1
            assert invs[0]["broker_origin"] == "supervisor_sim_broker"
            assert invs[0]["normalized_settings"]["clamp_mv"] == -40.0
            assert invs[0]["normalized_settings"]["clamp_start_ms"] == 10.0
            assert invs[0]["normalized_settings"]["clamp_dur_ms"] == 100.0
        finally:
            broker.stop()


def test_actor_visible_validators():
    # Test both Block 1 validators on valid synthetic shape + single-key rename rejection
    for task_name, valid_obj, rename_path in (
        (
            "pacing",
            {
                "trains": {
                    "slow": {
                        "beat_apd90_ms": [1.0, 2.0, 3.0, 4.0],
                        "beat4": {"baseline_mv": -85.0, "peak_mv": 30.0, "amplitude_mv": 115.0, "onset_ms": 1.0, "apd80_ms": 250.0, "apd90_ms": 300.0},
                        "apd90_beat4_minus_beat1_ms": 3.0,
                    },
                    "fast": {
                        "beat_apd90_ms": [1.0, 2.0, 3.0, 4.0],
                        "beat4": {"baseline_mv": -84.0, "peak_mv": 28.0, "amplitude_mv": 112.0, "onset_ms": 1.0, "apd80_ms": 200.0, "apd90_ms": 250.0},
                        "apd90_beat4_minus_beat1_ms": -2.0,
                    },
                },
                "restitution": {
                    "delta_peak_mv": -2.0,
                    "delta_apd80_ms": -50.0,
                    "delta_apd90_ms": -50.0,
                    "fast_shortens_apd90": True,
                    "fast_reduces_peak": True,
                    "fast_alternates": True,
                    "opposite_train_adaptation": True,
                },
            },
            ("restitution", "delta_apd90_ms"),
        ),
        (
            "voltage_clamp",
            {
                "steps": {
                    s: {"clamp_mv": v, "peak_inward_iion": -10.0, "peak_inward_time_ms": 10.5, "end_iion": 1.0, "end_vm_mv": v, "sample_count": 1001}
                    for s, v in (("step_m40", -40.0), ("step_m20", -20.0), ("step_0", 0.0), ("step_p20", 20.0))
                },
                "iv_summary": {
                    "most_negative_peak_step": "step_m20",
                    "most_negative_peak_iion": -10.0,
                    "delta_end_iion_p20_minus_m40": 1.0,
                    "end_iion_increases_m40_to_p20": True,
                    "clamp_voltage_reached_all_steps": True,
                },
            },
            ("iv_summary", "delta_end_iion_p20_minus_m40"),
        ),
    ):
        tdir = HERE / "block1" / task_name
        mod = _load_mod(tdir / "validate_answer.py", f"val_{task_name}")
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            shutil.copyfile(tdir / "answer.schema.json", ws / "answer.schema.json")
            for rel in mod.REQUIRED_FILES:
                p = ws / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"placeholder")
            (ws / "answer.json").write_text(json.dumps(valid_obj) + "\n")
            ok, errs = mod.validate_workspace(ws)
            assert ok and not errs, (task_name, errs)

            # Rename one key -> must fail!
            bad = json.loads(json.dumps(valid_obj))
            sec, key = rename_path
            bad[sec][key + "_typo"] = bad[sec].pop(key)
            (ws / "answer.json").write_text(json.dumps(bad) + "\n")
            ok_bad, errs_bad = mod.validate_workspace(ws)
            assert not ok_bad and errs_bad, f"{task_name}: rename should fail"


if __name__ == "__main__":
    test_broker_help_and_clamp()
    test_actor_visible_validators()
    print("CA39_HOST_BROKER_AND_BLOCK1_VALIDATORS_ALL_OK")
