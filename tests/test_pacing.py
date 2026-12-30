import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from autocarp.pacing import pace


class PacingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        exe = self.root / "bench"
        exe.write_text("""#!/usr/bin/env python3
import struct, pathlib, sys
print("private banner")
assert '--validate' in sys.argv and '--no-trace' in sys.argv
assert '--fout=cell' in sys.argv
assert sys.argv[sys.argv.index('--stim-start')+1]=='2.0'
assert sys.argv[sys.argv.index('--imp-par')+1]=='GNa*0.75,Gsi*1.3'
h='0 # is bigendian\\n'
for key,values in [('t',range(11)),('Vm',range(-80,-69))]:
    name='cell.'+key+'.bin'
    pathlib.Path(name).write_bytes(struct.pack('<11d',*values))
    h+=name+' Real 8 11\\n'
pathlib.Path('cell_header.txt').write_text(h)
""")
        exe.chmod(0o700)
        env = patch.dict(os.environ, AUTOCARP_BENCH=str(exe))
        env.start()
        self.addCleanup(env.stop)
        self.args = dict(
            output_dir="first",
            model="DrouhardRoberge",
            bcl_ms=200,
            duration_ms=10,
            numstim=1,
            dt_ms=0.02,
            dt_out_ms=1,
            stim_start_ms=2,
            stim_curr=40,
            stim_dur_ms=1,
            gna_scale=0.75,
            gsi_scale=1.3,
        )

    def test_receipt_and_no_overwrite(self):
        result = pace(self.root, self.args)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["min_mV"], -80)
        self.assertEqual(result["samples"], 11)
        receipt = self.root / result["receipt"]
        self.assertEqual(
            result["receipt_sha256"], hashlib.sha256(receipt.read_bytes()).hexdigest()
        )
        self.assertNotIn("private banner", receipt.read_text() + json.dumps(result))
        self.assertFalse(pace(self.root, self.args)["ok"])

    def test_fail_before_execution(self):
        (self.root / "link").symlink_to(self.root)
        with patch("autocarp.pacing.subprocess.run") as run:
            for changes in (
                dict(output_dir="../escape"),
                dict(output_dir="link"),
                dict(output_dir="/tmp"),
                dict(model="other"),
                dict(numstim=True),
                dict(numstim=2),
                dict(dt_ms=0),
                dict(dt_out_ms=0.03),
                dict(gna_scale=float("inf")),
                dict(gsi_scale=-1),
                dict(flags="--help"),
            ):
                self.assertFalse(pace(self.root, self.args | changes)["ok"], changes)
            for key in self.args.keys() - {"gna_scale", "gsi_scale"}:
                self.assertFalse(
                    pace(self.root, {k: v for k, v in self.args.items() if k != key})[
                        "ok"
                    ]
                )
            run.assert_not_called()

    def test_zero_exit_needs_trace(self):
        with patch("autocarp.pacing.subprocess.run") as run:
            run.return_value.returncode = 0
            self.assertFalse(pace(self.root, self.args)["ok"])
            self.assertFalse((self.root / "first/receipt.json").exists())
