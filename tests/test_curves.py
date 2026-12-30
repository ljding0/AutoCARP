import hashlib, json, tempfile, unittest
from pathlib import Path
from PIL import Image
from autocarp.curves import analyze


class TestCurves(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)

    def run_curve(self, data, **options):
        src = self.root / "input.csv"
        src.write_text(data)
        name = "restitution_slope" if "format" in options else "clamp_iv"
        r = analyze(
            self.root, name, dict(path=src.name, output_dir="export", **options)
        )
        self.assertEqual(src.read_text(), data)
        if not r["ok"]:
            return r
        path = self.root / r["artifact"]
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), r["sha256"])
        rec = json.loads(path.read_bytes())
        for n, h in rec["files"].items():
            self.assertEqual(
                hashlib.sha256((path.parent / n).read_bytes()).hexdigest(), h
            )
        with Image.open(path.with_suffix(".png")) as im:
            im.verify()
        return rec

    def test_slope(self):
        data = "di_ms,apd90_ms\n60,200\n20,160\n40,190\n80,195\n"
        r = self.run_curve(data, format="csv", di_window_ms=[20, 60])
        self.assertEqual(r["rows"], [[20, 160, 1.5], [40, 190, 0.5], [60, 200, None]])
        self.assertEqual(r["summary"]["ols_slope"], 1)
        self.assertFalse(self.run_curve(data, format="csv")["ok"])

    def test_bench(self):
        data = (
            "1 S 1 55 22 55 0 0 0 1\n2 P 1 60 90 30 0 0 0 1\n3 P 1 70 20 50 0 0 0 1\n"
        )
        self.assertEqual(
            self.run_curve(data, format="bench")["summary"]["ols_slope"], 0.5
        )

    def test_signed_window(self):
        data = "time_ms,current,voltage_mv\n0,-100,-40\n0,0,40\n1,-4,-40\n2,3,40\n2,-2,-40\n"
        r = self.run_curve(
            data, current_unit="pA/pF", statistic="min", window_ms=[1, 2]
        )
        self.assertEqual(r["rows"], [[-40, -4, 2], [40, 3, 1]])

    def test_invalid(self):
        for rows in ("20,1\n20,3", "5,nan\n10,4", "5,1\n10,inf", "20,3"):
            self.assertFalse(
                self.run_curve("di_ms,apd90_ms\n" + rows, format="csv")["ok"]
            )
        for rows in ("1,0,2\n2,0,2", "1,0,1\n1,1,0\n2,0,0\n2,0,2"):
            self.assertFalse(
                self.run_curve(
                    "voltage_mv,time_ms,current\n" + rows,
                    current_unit="nA",
                    statistic="mean",
                    window_ms=[0, 1],
                )["ok"]
            )
        self.assertFalse((self.root / "export").exists())
