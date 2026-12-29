"""Validate caller-selected regions on synthetic public fields at every coverage boundary."""

from itertools import product
import json
from pathlib import Path
from runpy import run_path
import shutil
import statistics
import tempfile
import unittest

from autocarp.measurements import measure
from evaluation.ca26 import oracle

STAGE = Path(__file__).resolve().parents[1] / "control_center/stages/ca-27"
DEMO = run_path(str(STAGE / "build.py"))


class RegionCoverageChecks(unittest.TestCase):
    def test_all_minima_preserve_raw_measurements_and_other_regions(self):
        files = sorted(n for n in oracle.PINS["bridge"] if n.endswith(".igb"))
        options = DEMO["options"](files)
        self.assertEqual(len(files), 12)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for file in files:
                shutil.copyfile(oracle.PUBLIC / "bridge" / file, root / file)
            plain = {k: v for k, v in options.items() if k != "regions"}
            result = measure(root, "field_crossings", plain)
            self.assertTrue(result["ok"], result)
            original = json.loads((root / plain["output"]).read_bytes())
            names = DEMO["LABELS"]
            # Deliberately use non-geometric ordering within each set.
            regions = [
                dict(
                    name=f"{name}-{k}",
                    nodes=list(reversed(range(9 * i, 9 * i + 9))),
                    min_count=k,
                )
                for (i, name), k in product(enumerate(names), range(1, 10))
            ]
            options.update(output="coverage.json", regions=regions)
            output = measure(root, "field_crossings", options)
            self.assertTrue(output["ok"], output)
            grouped = json.loads((root / "coverage.json").read_bytes())
            self.assertEqual(original["sources"], grouped["sources"])
            below = 0
            for raw, new in zip(original["records"], grouped["records"], strict=True):
                summaries = new["crossings"][0].pop("regions")
                self.assertEqual(raw, new)
                self.assertEqual(len(summaries), 27)
                times = raw["crossings"][0]["times_ms"]
                for region in regions:
                    vals = [times[n] for n in region["nodes"] if times[n] is not None]
                    valid = len(vals) >= region["min_count"]
                    below += int(not valid)
                    self.assertEqual(
                        summaries[region["name"]],
                        dict(
                            count=len(vals),
                            missing=9 - len(vals),
                            eligible=valid,
                            median_ms=statistics.median(vals) if valid else None,
                        ),
                    )
            self.assertEqual(grouped["summary"]["ineligible"], below)
            self.assertEqual(below, 21)

    def test_displayed_minimum_does_not_impute(self):
        receipt = json.loads((STAGE / "stations.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["oracle_sha256"], DEMO["PIN"])
        expected = oracle.reference("bridge")["stations"]
        self.assertEqual(receipt["stations"].keys(), expected.keys())
        for key, rows in receipt["stations"].items():
            self.assertEqual(len(rows), 3)
            for index, r in enumerate(rows):
                n = expected[key]["counts"][index]
                self.assertEqual(
                    r,
                    dict(
                        name=DEMO["LABELS"][index],
                        count=n,
                        missing=9 - n,
                        eligible=n >= 6,
                        median_ms=expected[key]["median_ms"][index],
                    ),
                )
        self.assertEqual(receipt["summary"]["ineligible"], 1)

    def test_offline_page_and_node_evidence(self):
        receipt = json.loads((STAGE / "stations.json").read_text(encoding="utf-8"))
        page = (STAGE / "index.html").read_text(encoding="utf-8")
        self.assertEqual(DEMO["render"](receipt), page)
        self.assertEqual(page.count("<li>"), 324)
        self.assertEqual(page.count('class="station withheld"'), 1)
        self.assertEqual(page.count("<details open>"), 2)
        for field, rows in receipt["stations"].items():
            times = receipt["times_ms"][field]
            self.assertEqual(len(times), 27)
            for i, row in enumerate(rows):
                valid = [t for t in times[i*9:i*9+9] if t is not None]
                self.assertEqual(row["count"], len(valid))
                self.assertEqual(row["median_ms"], statistics.median(valid) if len(valid) >= 6 else None)
