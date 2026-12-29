"""Offline CA-25 checks. Set CA25_WHEEL for a real pinned stdio replay."""
import asyncio
import json
import math
import os
from pathlib import Path
import tempfile
import unittest

from evaluation.ca25 import verify_measurements as verify


class MeasurementTests(unittest.TestCase):
    def test_interpolation_and_absence(self):
        samples = [(0, -25), (3, -20), (4, -20), (6, -30), (9, 0)]
        self.assertEqual(list(verify.rising(samples, -20)), [3, 7])
        self.assertEqual(verify.errors([], []), [])
        self.assertEqual(verify.errors([1e-10], [0]), [1e-10])
        for actual in ([], [1.01e-10], [math.nan]):
            with self.assertRaises(ValueError):
                verify.errors(actual, [0])

    def test_reject_modified_receipt_before_starting_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "modified.json"
            fake.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                asyncio.run(verify.verify(Path("unused.whl"), fake))

    @unittest.skipUnless(os.environ.get("CA25_WHEEL"), "provide CA25_WHEEL for the offline wheel check")
    def test_pinned_recording_server(self):
        receipt = Path(os.environ.get("CA25_RECEIPT", verify.RECEIPT))
        wheel = Path(os.environ["CA25_WHEEL"])
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "modified.whl"
            fake.write_bytes(wheel.read_bytes() + b"changed")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                asyncio.run(verify.verify(fake, receipt))
        replay = asyncio.run(verify.verify(wheel, receipt))
        recorded = json.loads(receipt.read_bytes())
        self.assertEqual(replay, {k: recorded[k] for k in replay})
        self.assertEqual(sum(row["n"] for row in replay["activation_batch"]), 10404)
        self.assertEqual(replay["trace_batch"]["matched_absences"], 1)
