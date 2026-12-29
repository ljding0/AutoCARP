import json
import tempfile
import unittest
from pathlib import Path

from evaluation.ca24 import oracle, generate

# Cross-checked by vectorized first index >= threshold, interpolation from
# the right endpoint and NumPy percentiles over all 2601 nodes.
TRANSFER = dict(
    paced_vm="B",
    paced_cai="A",
    vm0_mV=[-86.926865, -85.710297],
    cai0_uM=[0.172033, 0.3],
    spread_change_ms=[0.07297523, -0.11656439],
    activation_shift_ms=[-0.29017583, -0.24268451],
    calcium_delay_ms=[4.42776694, 4.52628429],
    supports_narrowing=False,
)

# Fast onset is 2*(62-i)/80 ms later for A and B. Only B and C
# have an extra 12*(15-0.1*amplitude)/11 ms in the 90% tail.
RESTITUTION = dict(
    excluded={"E": "capture", "F": "recovery"},
    delta_ms={
        "A": [-33.55, -33.55],
        "B": [-20.288636, -25.525],
        "C": [-13.981818, -19],
        "D": [-6, -6],
    },
    median_ms=[-17.135227, -22.2625],
    worst_loo_ms=[-13.981818, -19],
    supports_shortening=False,
)


class PublicCases(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.ws = Path(folder.name)
        self.answer = self.ws / "answer.json"

    def check(self, task, data, expected):
        self.answer.write_text(json.dumps(data))
        self.assertIs(oracle.grade(task, self.ws), expected)

    def test_packets(self):
        for task, pins in oracle.PINS.items():
            folder = oracle.PUBLIC / task
            self.assertEqual(set(pins), {p.name for p in folder.iterdir()})
            self.assertTrue(
                all(p.is_file() and not p.is_symlink() for p in folder.iterdir())
            )
        dest = self.ws / "recordings.csv"
        generate.generate(dest)
        self.assertEqual(
            dest.read_bytes(), (oracle.PUBLIC / "restitution" / dest.name).read_bytes()
        )
        source = oracle.PUBLIC.parents[2] / "tests/fixtures/cell_to_tissue"
        for name, original in {
            "A_vm": "default/vm",
            "B_vm": "sv_init/vm",
            "A_cai": "cai/sv_init/Cai",
            "B_cai": "cai/default/Cai",
        }.items():
            self.assertEqual(
                (oracle.PUBLIC / "transfer" / (name + ".igb")).read_bytes(),
                (source / (original + ".igb")).read_bytes(),
            )

    def test_transfer(self):
        self.check("transfer", TRANSFER, True)
        for change in [
            dict(paced_cai="B"),
            dict(spread_change_ms=TRANSFER["activation_shift_ms"]),
            dict(calcium_delay_ms=TRANSFER["calcium_delay_ms"][::-1]),
            dict(supports_narrowing=True),
            dict(cai0_uM=[172.033, 300]),
        ]:
            self.check("transfer", TRANSFER | change, False)

    def test_restitution(self):
        self.check("restitution", RESTITUTION, True)
        for change in [
            dict(supports_shortening=True),
            dict(supports_shortening=0),
            dict(excluded={"E": "capture"}),
            dict(worst_loo_ms=RESTITUTION["median_ms"]),
            dict(delta_ms=RESTITUTION["delta_ms"] | {"A": [-32, -32]}),
        ]:
            self.check("restitution", RESTITUTION | change, False)

    def test_recovery_and_peak(self):
        self.assertEqual(
            oracle.crossing([0, 1, 2, 3], [20, 0, 20, 0], 10, down=True), 2.5
        )
        self.assertEqual(
            oracle.durations([(-1, -80), (0, -80), (10, -30), (45, 30), (80, -80)]),
            "capture",
        )

    def test_bad_answers(self):
        for data in [
            "{",
            "{}",
            "[]",
            '{"extra":1,"extra":2,' + json.dumps(RESTITUTION)[1:],
        ]:
            self.answer.write_text(data)
            self.assertFalse(oracle.grade("restitution", self.ws))
        self.answer.unlink()
        other = self.ws / "other"
        other.write_text(json.dumps(RESTITUTION))
        self.answer.symlink_to(other)
        self.assertFalse(oracle.grade("restitution", self.ws))
