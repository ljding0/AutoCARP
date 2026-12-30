"""Export the upstream tutorial's own activation maps from a completed run."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent


def export(root):
    hashes = {}

    def read(path):
        raw = path.read_bytes()
        hashes[
            path.name if path.parent == root else path.parent.name + "/" + path.name
        ] = sha256(raw).hexdigest()
        return raw

    (mesh,) = root.glob("meshes/*/block.pts")
    points = read(mesh).decode().splitlines()
    coordinates = [list(map(float, p.split())) for p in points[1:]]
    if points[0].strip() != "441" or coordinates != [
        [500 * x, 500 * y, 0] for y in range(21) for x in range(21)
    ]:
        raise ValueError("Unexpected mesh or node order")
    fields = {}
    for mode in ("RegionWise", "GradientWise"):
        directory = root / f"rg_500_{mode}_0.10-2.00"
        params = dict(
            line.split("=", 1)
            for line in read(directory / "parameters.par").decode().splitlines()
            if "=" in line
        )
        params = {k.strip(): v.strip() for k, v in params.items()}
        for key, val in {
            "lats[0].threshold": "-75",
            "lats[1].threshold": "-75",
            "dt": "20",
            "tend": "300",
            "imp_region[0].im": "MahajanShiferaw",
        }.items():
            if params[key] != val:
                raise ValueError(key)

        def numbers(name):
            a = list(map(float, read(directory / name).split()))
            if len(a) != 441:
                raise ValueError(name)
            return a

        dep, rep = (
            numbers(f"init_acts_{label}-thresh.dat") for label in ("depol", "repol")
        )
        apd = numbers("APD.dat")
        if any(
            not (0 <= a < b <= 300 and abs((b - a) - c) < 1e-8)
            for a, b, c in zip(dep, rep, apd, strict=True)
        ):
            raise ValueError("Event discrepancy")
        vm = read(directory / "vm.igb")
        high = {
            (i // 441, i % 441)
            for i, (v,) in enumerate(struct.iter_unpack("<f", vm[1024:]))
            if v > 100
        }
        if {i for i, n in high} != set(range(3, 15)) or {n for i, n in high} != {
            n for n in range(441) if n % 21 < 6
        }:
            raise ValueError("Stimulus strip changed")
        fields[mode] = apd
    delta = list(map(float, read(root / "rg_500_DeltaAPD_0.10-2.00.dat").split()))
    if delta != [
        g - r for g, r in zip(fields["GradientWise"], fields["RegionWise"], strict=True)
    ]:
        raise ValueError("Difference map mismatch")
    return dict(
        example="02_EP_tissue/05C_Regions_vs_Gradients",
        model="MahajanShiferaw",
        step_us=20,
        threshold_mV=-75,
        spacing_um=500,
        hashes=hashes,
        ms=fields,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = export(args.run)
    raw = "const tutorialSheet = " + json.dumps(data, allow_nan=False, indent=2) + ";\n"
    out = HERE / "sheet.js"
    if args.check:
        if out.read_text() != raw:
            raise SystemExit("Sheet evidence changed")
    else:
        out.write_text(raw)
