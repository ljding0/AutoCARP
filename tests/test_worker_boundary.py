import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from autocarp._worker import worker_command


class WorkerBoundaryTests(unittest.TestCase):
    def test_paths_are_local_to_child(self):
        poison = dict.fromkeys(
            ("PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE", "VIRTUAL_ENV"), "host-only"
        )
        with patch.dict(os.environ, poison):
            for module in (
                "workflow_jobs",
                "plotting",
                "study_visuals",
                "report_document",
            ):
                command, env = worker_command(
                    sys.executable, module, "payload with spaces"
                )
                self.assertFalse(set(poison).intersection(env))
                self.assertEqual(command[-2:], [module, "payload with spaces"])
                self.assertEqual(os.environ["PYTHONPATH"], "host-only")

    def test_only_package_is_visible(self):
        import shutil

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package = root / "autocarp"
            package.mkdir()
            (package / "__init__.py").write_text("")
            (package / "plotting.py").write_text(
                "import importlib.util,sys\n"
                'assert importlib.util.find_spec("host_private_dependency") is None\n'
                "print(sys.argv[1])\n"
            )
            (root / "host_private_dependency.py").write_text("raise RuntimeError()")
            command, env = worker_command(sys.executable, "plotting", "argument")
            command[3] = shutil.copy(command[3], package)
            result = subprocess.check_output(command, env=env, cwd=root, text=True)
            self.assertEqual(result.strip(), "argument")
