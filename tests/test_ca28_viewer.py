"""Check the tutorial viewer against the original inputs and session evidence."""

import hashlib
import json
import unittest
from pathlib import Path
from runpy import run_path

from evaluation.ca28 import oracle

STAGE = Path(__file__).resolve().parents[1] / "control_center/stages/ca-28"


class TutorialViewerTests(unittest.TestCase):
    def test_beats(self):
        build = run_path(str(STAGE / "export_beats.py"))
        self.assertEqual(
            (STAGE / "tension.js").read_text(),
            build["export"](oracle.PUBLIC / "stretch/em_beats.csv"),
        )

    def test_map(self):
        data = json.loads(
            (STAGE / "sheet.js")
            .read_text()
            .removeprefix("const tutorialSheet = ")
            .strip()
            .removesuffix(";")
        )
        for mode in ("Region", "Gradient"):
            folder = f"rg_500_{mode}Wise_0.10-2.00/"
            self.assertEqual(
                data["hashes"][folder + "vm.igb"],
                oracle.PINS["gradient"][mode.lower() + "_vm.igb"],
            )
            events = data["ms"][mode + "Wise"]
            self.assertEqual(len(events), 441)
            serialized = "".join(f"{t}\n" for t in events).encode()
            self.assertEqual(
                hashlib.sha256(serialized).hexdigest(),
                data["hashes"][folder + "APD.dat"],
            )
