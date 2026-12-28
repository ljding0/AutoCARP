import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation.ca23 import oracle as o, protocol as p


class PublicCases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name)
        self.answer = self.ws / "answer.json"

    def check(self, key, value, expected):
        self.answer.write_text(json.dumps(value))
        self.assertEqual(o.grade(key, self.ws), expected)

    def test_clamp_hand_calculation(self):
        # Unit-height areas are 0.75 + 2 + 1 and 2 + 1 ms.
        def window(a, b, q, slow, fast, interaction):
            return dict(
                start_ms=a,
                end_ms=b,
                charge_nc_cm2=dict(zip(["S1", "S2", "F1", "F2"], q)),
                slow_delta_nc_cm2=slow,
                fast_delta_nc_cm2=fast,
                interaction_nc_cm2=interaction,
                reduces_both=False,
            )

        answer = dict(
            excluded_ids=["F3", "S3"],
            sign_robust=True,
            windows=[
                window(2, 8, [15, 7.5, 11.25, 15], -7.5, 3.75, 11.25),
                window(3, 7, [12, 6, 9, 12], -6, 3, 9),
            ],
        )
        self.check("clamp", answer, True)
        for change in [
            dict(excluded_ids=["S3"]),
            dict(sign_robust=False),
            dict(windows=answer["windows"][::-1]),
        ]:
            self.check("clamp", answer | change, False)
        first, last = answer["windows"]
        for change in [
            dict(interaction_nc_cm2=-11.25),
            dict(fast_delta_nc_cm2=-3.75),
            dict(charge_nc_cm2=first["charge_nc_cm2"] | {"S1": 16}),
            dict(reduces_both=0),
        ]:
            self.check("clamp", answer | dict(windows=[first | change, last]), False)

    def test_activation_hand_calculation(self):
        def row(h, a, b, d, v):
            return dict(
                threshold_mv=h,
                arrival_ms=[a, b, None],
                delay_ms=d,
                speed_m_per_s=v,
                direction="A_to_B",
            )

        answer = dict(
            thresholds=[
                row(-10, 7, 10, 3, 4),
                row(0, 7.5, 11.5, 4, 3),
                row(10, 8, 40 / 3, 16 / 3, 2.25),
            ],
            phie_midpoints_ms=[14, 9.5],
            phie_direction="B_to_A",
            vm_robust=True,
            both_support_a_to_b=False,
            all_sites_at_zero=False,
        )
        self.check("activation", answer, True)
        for change in [
            dict(phie_midpoints_ms=[18, 18]),
            dict(phie_direction="A_to_B"),
            dict(both_support_a_to_b=True),
            dict(all_sites_at_zero=0),
            dict(vm_robust=False),
        ]:
            self.check("activation", answer | change, False)
        for change in [
            dict(arrival_ms=[7.5, 11.5, 0]),
            dict(arrival_ms=[1.5, 5.5, None]),
            dict(arrival_ms=[11.75, 11.5, None]),
            dict(speed_m_per_s=3000),
            dict(delay_ms=float("nan")),
        ]:
            bad = json.loads(json.dumps(answer))
            bad["thresholds"][1].update(change)
            self.check("activation", bad, False)

    def test_submission_boundary(self):
        self.assertFalse(o.grade("activation", self.ws))
        good = json.dumps(o.reference("activation"))
        for text in (
            "{",
            good.replace("14.0", "1e999"),
            good.replace("14.0", "14.000002"),
            '{"vm_robust":true,' + good[1:],
        ):
            self.answer.write_text(text)
            self.assertFalse(o.grade("activation", self.ws))
        other = self.ws / "other"
        other.write_text(good)
        self.answer.unlink()
        self.answer.symlink_to(other)
        self.assertFalse(o.grade("activation", self.ws))
        with (
            patch.object(o, "PINS", {"activation": ("bad", "bad")}),
            self.assertRaises(ValueError),
        ):
            o.grade("activation", self.ws)


class ProtocolTests(unittest.TestCase):
    def test_disjoint(self):
        def h(x):
            return hashlib.sha256(str(x).encode()).hexdigest()

        rows = [
            (s, f, i, *(h((s, f, i, j)) for j in range(3)))
            for s in ("locked", "calibration")
            for f in p.FAMILIES
            for i in range(3)
        ]
        p.validate_partition(rows)
        for bad in [
            rows[:-1],
            rows + [rows[0]],
            rows[:-1] + [rows[-1][:3] + rows[0][3:]],
            rows[:-1] + [rows[-1][:-1] + (o.PINS["clamp"][0],)],
        ]:
            with self.assertRaises(ValueError):
                p.validate_partition(bad)

    def test_native_only(self):
        def panel(results):
            return [
                (m, i, t, "native", results[j])
                for j, (m, i, t) in enumerate(
                    ((m, i, t) for m in p.CALIBRATORS for i in range(3) for t in (1, 2))
                )
            ]

        rows = panel(["pass", "decision"] * 6)
        self.assertTrue(p.calibration(rows)["eligible_for_review"])
        for bad in [
            rows[:-1],
            rows + rows[:1],
            [("mistral", 0, 1, "autocarp", "pass")] + rows[1:],
        ]:
            with self.assertRaises(ValueError):
                p.calibration(bad)
        for result in [
            ["pass"] * 12,
            ["measurement"] * 12,
            ["pass", "timeout"] * 6,
            ["pass", "delivery"] * 6,
            ["pass"] * 6 + ["decision"] * 6,
            ["infrastructure", "decision"] + ["pass", "decision"] * 5,
        ]:
            self.assertFalse(p.calibration(panel(result))["eligible_for_review"])
