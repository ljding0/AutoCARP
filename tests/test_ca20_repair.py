import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

try:
    import numpy
except ImportError:
    numpy = None


@unittest.skipUnless(numpy is not None, "requires scientific Python")
class GraderRepair(unittest.TestCase):
    def setUp(self):
        from evaluation.unseen import verify

        self.v = verify
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.nested = self.root / "component"
        self.nested.mkdir()
        (self.nested / "model_trace_header.txt").write_text("sv->CaSR\nIKr\nV\n")

    def header(self, prefix):
        path = self.nested / (prefix + "_header.txt")
        lines = ["0 # is bigendian"]
        for field in ["Vm", "Iion", "t"]:
            name = prefix + "." + field + ".bin"
            (self.nested / name).write_bytes(bytes(16))
            lines.append(name + " Real 8 2")
        path.write_text("\n".join(lines))
        return path

    def test_trace_prefix_nested(self):
        h = self.header("step_trace")
        self.assertEqual(self.v._clamp_header(self.root), h)
        (self.nested / "step_trace.Vm.bin").write_bytes(b"")
        with self.assertRaises(ValueError):
            self.v._clamp_header(self.root)

    def test_sidecar_alone_or_ambiguous(self):
        with self.assertRaises(ValueError):
            self.v._clamp_header(self.root)
        self.header("step")
        self.header("step_trace")
        with self.assertRaises(ValueError):
            self.v._clamp_header(self.root)

    def test_missing_pdf_stops_before_output(self):
        from evaluation.unseen.run import run_cohort

        target = self.root / "attempt"
        with patch.dict(sys.modules, {"pypdf": None}), self.assertRaises(ImportError):
            run_cohort(
                target, {"strict_isolation": True}, [{"kind": "equilibration-workflow"}]
            )
        self.assertFalse(target.exists())
