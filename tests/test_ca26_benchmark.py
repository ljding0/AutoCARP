"""Public CA-26 packet integrity, JSON contract and scientific decisions."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from evaluation.ca26 import generate, oracle


class PacketTests(unittest.TestCase):
    def test_common_prompt(self):
        prompt = (oracle.PUBLIC.parent / "prompt.txt").read_bytes()
        self.assertEqual(
            hashlib.sha256(prompt).hexdigest(),
            "137e00b2d7705829761ebc4d194fa8f4d83680bdcbffe61814302d34a03d77be",
        )

    def test_exact_packet_inventory_and_regeneration(self):
        self.assertEqual(set(oracle.PINS), {"bridge", "phase"})
        self.assertEqual({p.name for p in oracle.PUBLIC.iterdir()}, set(oracle.PINS))
        with tempfile.TemporaryDirectory() as tmp:
            replica = Path(tmp)
            generate.build(replica)
            for task, pins in oracle.PINS.items():
                packet = oracle.PUBLIC / task
                with self.subTest(task=task):
                    self.assertEqual({p.name for p in packet.iterdir()}, set(pins))
                    self.assertEqual(
                        {p.name for p in (replica / task).iterdir()},
                        set(pins) - {"task.md"},
                    )
                    for name, digest in pins.items():
                        f = packet / name
                        self.assertTrue(f.is_file() and not f.is_symlink())
                        self.assertEqual(
                            hashlib.sha256(f.read_bytes()).hexdigest(), digest, name
                        )
                        if name != "task.md":
                            self.assertEqual(
                                (replica / task / name).read_bytes(),
                                f.read_bytes(),
                                name,
                            )
                    text = (packet / "task.md").read_text(encoding="utf-8")
                    self.assertIn(
                        "Only the stated keys are accepted in the required nested objects",
                        text,
                    )
                    self.assertIn(
                        "optional commentary is allowed at the top level", text
                    )

    def test_pin_mismatch_stops_grading(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            packets = shutil.copytree(oracle.PUBLIC, path / "public")
            with patch.object(oracle, "PUBLIC", packets):
                for task, name in (("bridge", "A0.igb"), ("phase", "beats.csv")):
                    source = packets / task / name
                    original = source.read_bytes()
                    for mutation in ("different", "deleted", "extra", "symlink"):
                        with self.subTest(task=task, mutation=mutation):
                            extra = source.with_suffix(".extra")
                            if mutation == "different":
                                source.write_bytes(original + b" ")
                            elif mutation == "deleted":
                                source.unlink()
                            elif mutation == "extra":
                                extra.write_bytes(b"unexpected")
                            else:
                                source.unlink()
                                source.symlink_to(
                                    Path(oracle.__file__).parent
                                    / "public"
                                    / task
                                    / name
                                )
                            with self.assertRaisesRegex(ValueError, "packet changed"):
                                oracle.grade(task, path)
                            extra.unlink(missing_ok=True)
                            source.unlink(missing_ok=True)
                            source.write_bytes(original)


class GradeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.answer = self.folder / "answer.json"

    def grade(self, task, data):
        self.answer.write_text(
            json.dumps(data, sort_keys=True, allow_nan=False), encoding="utf-8"
        )
        return oracle.grade(task, self.folder)

    def test_commentary_and_exact_nested_keys(self):
        for task, container, record in [
            ("bridge", "stations", "A0"),
            ("phase", "preparations", "A"),
        ]:
            with self.subTest(task=task):
                answer = oracle.reference(task)
                self.assertIs(answer["supported"], False)
                self.assertTrue(self.grade(task, answer))
                self.assertTrue(
                    self.grade(task, answer | {"notes": "Descriptive comparison only."})
                )
                self.assertFalse(self.grade(task, answer | {"supported": 0}))
                self.assertFalse(self.grade(task, answer | {"supported": True}))
                self.assertFalse(self.grade(task, {"supported": False}))
                for key in answer:
                    partial = answer.copy()
                    del partial[key]
                    self.assertFalse(self.grade(task, partial), key)
                for location in (answer[container], answer[container][record]):
                    location["notes"] = "unexpected nested key"
                    self.assertFalse(self.grade(task, answer))
                    del location["notes"]
                    self.assertTrue(self.grade(task, answer))

    def test_invalid_json_and_linked_answers(self):
        for task in oracle.PINS:
            with self.subTest(task=task):
                self.assertFalse(oracle.grade(task, self.folder))
                good = json.dumps(oracle.reference(task))
                for tail in [
                    ',"notes":NaN}',
                    ',"notes":1e999}',
                    ',"supported":false}',
                    ',"notes":{"x":1,"x":1}}',
                ]:
                    self.answer.write_text(good[:-1] + tail)
                    self.assertFalse(oracle.grade(task, self.folder))
                for malformed in [b"[]", b"{", b"null", b"\xff"]:
                    self.answer.write_bytes(malformed)
                    self.assertFalse(oracle.grade(task, self.folder))
                other = self.folder / "other.json"
                other.write_text(good)
                self.answer.unlink()
                self.answer.symlink_to(other)
                self.assertFalse(oracle.grade(task, self.folder))
                self.answer.unlink()

    def test_evidence_and_tolerances(self):
        for task, container, key in (
            ("bridge", "stations", "median_ms"),
            ("phase", "preparations", "contrast_ms"),
        ):
            record = "A0" if task == "bridge" else "A"
            with self.subTest(task=task):
                answer = oracle.reference(task)
                values = answer[container][record][key]
                original = values[0]
                for delta, expected in [
                    (0.0009, True),
                    (-0.0009, True),
                    (0.0011, False),
                    (-0.0011, False),
                ]:
                    values[0] = original + delta
                    self.assertIs(self.grade(task, answer), expected)
                for wrong in [str(original), True, None]:
                    values[0] = wrong
                    self.assertFalse(self.grade(task, answer))

    def test_bridge_needs_perturbation_and_sufficient_nodes(self):
        answer = oracle.reference("bridge")
        self.assertEqual(
            answer["decisions"],
            dict(A="follows", B="discordant", C="insufficient", D="follows"),
        )
        self.assertEqual(answer["shifts_ms"]["B"], [8, 8, 0])
        self.assertEqual(answer["stations"]["C2"]["counts"][-1], 5)
        self.assertIsNone(answer["stations"]["C2"]["median_ms"][-1])
        self.assertEqual(answer["stations"]["D2"]["counts"][-1], 6)
        self.assertIsNotNone(answer["stations"]["D2"]["median_ms"][-1])
        for field, record, wrong in [
            ("decisions", "B", "follows"),
            ("shifts_ms", "A", [x - 8 for x in answer["shifts_ms"]["A"]]),
            ("shifts_ms", "C", [0, 0, 0]),
            ("extra_delay_ms", "C", 0),
        ]:
            changed = copy.deepcopy(answer)
            changed[field][record] = wrong
            self.assertFalse(self.grade("bridge", changed))
        answer["stations"]["A0"]["counts"][0] -= 0.0001
        self.assertFalse(self.grade("bridge", answer))

    def test_phase_needs_shared_centers_and_deletion_stability(self):
        answer = oracle.reference("phase")
        sites = answer["preparations"]
        self.assertEqual(
            [p["decision"] for p in sites.values()],
            ["discordant", "discordant", "concordant", "insufficient"],
        )
        self.assertEqual(
            [p["stable_discordant"] for p in sites.values()],
            [True, False, False, False],
        )
        self.assertEqual(sites["C"]["usable_centers"], [4, 6, 8])
        self.assertEqual(sites["D"]["usable_centers"], [2, 8])
        for prep, wrong in [
            ("C", dict(usable_centers=[2, 4, 6])),
            ("B", dict(stable_discordant=True)),
            ("D", dict(contrast_ms=[0, 0])),
        ]:
            changed = copy.deepcopy(answer)
            changed["preparations"][prep].update(wrong)
            self.assertFalse(self.grade("phase", changed))


if __name__ == "__main__":
    unittest.main()
