"""Independent vectorized solution of the two public CA-26 packets."""

from pathlib import Path
import csv
import json
import tempfile
import unittest

try:
    import numpy as np
except ImportError:
    np = None

from evaluation.ca26 import oracle

PACKET = Path(__file__).resolve().parents[1] / "evaluation/ca26/public"


def fields():
    runs = {}
    stations = {}
    with (PACKET / "bridge/manifest.csv").open() as f:
        for row in csv.DictReader(f):
            p = PACKET / "bridge" / row["file"]
            h = dict(
                k.split(":") for k in p.read_bytes()[:1024].decode("ascii").split()
            )
            assert (h["unites"], h["unites_t"], h["type"], h["systeme"]) == (
                "mV",
                "ms",
                "float",
                "little_endian",
            )
            v = np.fromfile(p, dtype="<f4", offset=1024).reshape(-1, 27).astype(float)
            assert v.shape == (int(h["t"]), 27) and np.isfinite(v).all()
            assert np.all(v[0] < -25)
            # First true sample, then interpolate backwards to the crossing.
            hits = v >= -25
            j = hits.argmax(axis=0)
            i = np.flatnonzero(j)
            k = j[i]
            positions = np.full(27, np.nan)
            positions[i] = k - (v[k, i] + 25) / (v[k, i] - v[k - 1, i])
            assert np.any(positions[i] != np.round(positions[i]))
            t = (float(h["org_t"]) + positions * float(h["inc_t"])).reshape(3, 9)
            kept = np.isfinite(t).sum(axis=1)
            mid = np.nanmedian(t, axis=1)
            mid[kept < 6] = np.nan
            stations[row["id"]] = dict(
                counts=kept.tolist(),
                median_ms=[float(x) if np.isfinite(x) else None for x in mid],
            )
            runs[row["preparation"], row["condition"]] = mid
    decisions = {}
    shifts = {}
    extra = {}
    for label in "ABCD":
        matrix = np.vstack(
            [runs[label, mode] for mode in ("reference", "early", "late")]
        )
        changes = np.diff(matrix[1:], axis=0)[0]
        order = (np.diff(matrix, axis=1) > 0).all(axis=1)
        lengths = matrix[:, 2] - matrix[:, 0]
        if np.isnan(matrix).any() or not order[0] or abs(changes[0] - 8) > 1:
            decisions[label] = "insufficient"
            shifts[label] = None
            extra[label] = None
        else:
            decisions[label] = (
                "follows"
                if order.all() and np.max(np.abs(changes - 8)) <= 1
                else "discordant"
            )
            shifts[label] = changes.tolist()
            extra[label] = float(np.diff(lengths)[0])
    return dict(
        stations=stations,
        decisions=decisions,
        shifts_ms=shifts,
        extra_delay_ms=extra,
        supported=sum(v == "follows" for v in decisions.values()) >= 3,
    )


def beats(transient=False):
    data = np.genfromtxt(
        PACKET / "phase/beats.csv",
        names=True,
        delimiter=",",
        dtype=None,
        encoding="utf8",
    )
    order = np.argsort(data, order=["preparation", "site", "beat", "time_ms"])
    a = data[order].reshape(4, 2, 9, -1)
    assert np.all(a["beat"] == np.arange(1, 10)[None, None, :, None])
    assert np.all(a["preparation"] == np.array(list("ABCD"))[:, None, None, None])
    assert np.all(a["site"] == np.array(["L", "R"])[None, :, None, None])
    assert (np.diff(a["stimulus_ms"], axis=-1) == 0).all()
    x = a["time_ms"] - a["stimulus_ms"]
    y = a["Vm_mV"]
    assert (np.diff(x, axis=-1) > 0).all() and np.isfinite(y).all()
    apd = np.full((4, 2, 9), np.nan)
    for ix in np.ndindex(apd.shape):
        t = x[ix]
        v = y[ix]
        b = v[t < 0].mean()
        m = np.where((t >= 0) & (t <= 30), v, -np.inf).argmax()
        if v[m] - b < 70:
            continue
        start = np.flatnonzero((v >= -20) & (t >= 0) & (t <= t[m]))
        if not len(start):
            continue
        i = start[0]
        t0 = np.interp(-20, v[i - 1 : i + 1], t[i - 1 : i + 1])
        level = 0.2 * v[m] + 0.8 * b
        # Last above-level sample distinguishes stable recovery from a transient dip.
        if transient:
            j = np.flatnonzero((np.arange(len(v)) > m) & (v <= level))
            if not len(j):
                continue
            k = j[0] - 1
        else:
            k = np.flatnonzero(v > level)[-1]
            if k + 1 == len(v):
                continue
        t1 = np.interp(level, v[k : k + 2][::-1], t[k : k + 2][::-1])
        apd[ix] = t1 - t0
    assert (
        np.isnan(apd).sum() == 2 and np.isnan(apd[2, 0, 1]) and np.isnan(apd[3, 1, 4])
    )
    contrasts = -np.diff(apd, n=2, axis=2)[:, :, ::2] / 2
    out = {}

    def label(vals):
        a, b = np.median(vals, axis=1)
        if abs(a) < 10 or abs(b) < 10:
            return "weak"
        return "discordant" if (a > 0) != (b > 0) else "concordant"

    for key, values in zip("ABCD", contrasts, strict=True):
        mask = np.isfinite(values).all(axis=0)
        kept = values[:, mask]
        enough = mask.sum() >= 3
        result = label(kept) if enough else "insufficient"
        stable = result == "discordant" and all(
            label(np.delete(kept, i, axis=1)) == "discordant"
            for i in range(kept.shape[1])
        )
        out[key] = dict(
            usable_centers=np.arange(2, 9, 2)[mask].tolist(),
            contrast_ms=np.median(kept, axis=1).tolist() if enough else None,
            decision=result,
            stable_discordant=stable,
        )
    return (
        dict(
            preparations=out,
            supported=sum(p["stable_discordant"] for p in out.values()) >= 2,
        ),
        apd,
        contrasts,
    )


@unittest.skipIf(np is None, "independent numerical cross-check requires NumPy")
class IndependentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workspace = Path(tmp.name)

    def check_answer(self, task, data):
        (self.workspace / "answer.json").write_text(
            json.dumps(data, allow_nan=False), encoding="utf-8"
        )
        return oracle.grade(task, self.workspace)

    def compare(self, a, b):
        if isinstance(a, dict):
            self.assertEqual(a.keys(), b.keys())
            for k, v in a.items():
                self.compare(v, b[k])
        elif isinstance(a, list):
            self.assertEqual(len(a), len(b))
            for x, y in zip(a, b):
                self.compare(x, y)
        elif type(a) is float:
            self.assertAlmostEqual(a, b, delta=1e-9)
        else:
            self.assertIs(type(a), type(b))
            self.assertEqual(a, b)

    def test_absolute_field_times_and_missing_nodes(self):
        result = fields()
        self.compare(result, oracle.reference("bridge"))
        self.assertTrue(self.check_answer("bridge", result))

    def test_interleaved_beats_and_paired_contrasts(self):
        result, _, _ = beats()
        self.compare(result, oracle.reference("phase"))
        self.assertTrue(self.check_answer("phase", result))

    def test_first_transient_recovery_changes_the_decision(self):
        early = beats(transient=True)[0]
        self.assertEqual(early["preparations"]["A"]["decision"], "weak")
        self.assertFalse(self.check_answer("phase", early))

    def test_renumbering_after_a_missed_beat_fails(self):
        result, apd, _ = beats()
        values = apd[2]
        reduced = values[:, np.isfinite(values).all(axis=0)]
        wrong = -np.diff(reduced, n=2, axis=1)[:, ::2] / 2
        result["preparations"]["C"].update(
            usable_centers=list(range(2, reduced.shape[1], 2)),
            contrast_ms=np.median(wrong, axis=1).tolist(),
        )
        self.assertFalse(self.check_answer("phase", result))

    def test_independent_masks_and_unadjusted_means_fail(self):
        result, apd, contrasts = beats()
        for label, wrong in [
            ("C", np.nanmedian(contrasts[2], axis=1)),
            ("B", apd[1, :, 1::2].mean(axis=1) - apd[1, :, ::2].mean(axis=1)),
        ]:
            with self.subTest(preparation=label):
                # Change just one reported contrast and retain all other evidence.
                before = result["preparations"][label]["contrast_ms"]
                result["preparations"][label]["contrast_ms"] = wrong.tolist()
                self.assertFalse(self.check_answer("phase", result))
                result["preparations"][label]["contrast_ms"] = before


if __name__ == "__main__":
    unittest.main()
