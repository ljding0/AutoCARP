"""Keep recovery plots and model comparisons traceable to their source data."""

import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest

from evaluation.ca30 import oracle

CENTER = Path(__file__).resolve().parents[1] / "control_center"
STAGE = CENTER / "stages/ca-30"


class BenchViewerTests(unittest.TestCase):
    def test_reference_signals(self):
        raw = (STAGE / "signals.js").read_text()
        self.assertEqual(run_path(str(STAGE / "export.py"))["export"](), raw)
        data = json.loads(
            raw.removeprefix("const signals = ").strip().removesuffix(";")
        )
        refs = {
            f"Beat {n}": beat for n, beat in oracle.reference("pacing")["beats"].items()
        }
        refs.update(
            {
                k.title(): v
                for k, v in oracle.reference("contrast")["conditions"].items()
            }
        )
        self.assertEqual(data.keys(), refs.keys())
        for label, beat in refs.items():
            with self.subTest(label=label):
                value = data[label]
                self.assertEqual(len(value["vm"]), 501)
                self.assertAlmostEqual(value["onset"], beat["onset_ms"], places=9)
                self.assertAlmostEqual(value["peak"], beat["peak_mv"], places=9)
                for f in ("80", "90"):
                    measure = value["recovery"][f]
                    self.assertAlmostEqual(
                        measure["duration"], beat[f"apd{f}_ms"], places=9
                    )
                    self.assertAlmostEqual(
                        measure["time"] - value["onset"], measure["duration"], places=9
                    )

    def test_report(self):
        r = run_path(str(STAGE / "results.py"))
        rows = r["load"](r["SOURCE"])
        pages = tuple((d / "index.html").read_text() for d in (CENTER, STAGE))
        self.assertEqual(r["render"](*pages, rows), pages)
        for tier, pairs in (("2", ((0, 1), (5, 4))), ("3", ((3, 2), (6, 7)))):
            table = (
                pages[0]
                .split(f'<table aria-labelledby="tier-{tier}-models">')[1]
                .split("</table>")[0]
            )
            part = table.split(f"<!-- ca30 tier {tier} -->")[1].split("</tbody>")[0]
            self.assertIn("CA-29", table)
            self.assertIn("CA-20", table)
            self.assertIn("CA-30 total", part)
            pos = 0
            for pair in pairs:
                for slot in pair:
                    self.assertEqual(rows[slot]["tier"], tier)
                    pos = part.index(f"{float(rows[slot]['seconds']):.2f} s", pos) + 1
        for page in pages:
            self.assertNotIn("CA30_", page)
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "modified.csv"
            source = r["SOURCE"].read_text()
            for wrong in (
                source.replace(",4083,", ",5987,"),
                source.replace(",pacing,", ",contrast,"),
                "\n".join(source.splitlines()[:-1]),
            ):
                p.write_text(wrong)
                with self.assertRaises(ValueError):
                    r["load"](p)
