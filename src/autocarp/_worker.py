"""Start an AutoCARP module without exporting the host interpreter's packages."""
import importlib.util
import os
from pathlib import Path
import runpy
import sys


def worker_command(python, module, *args):
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE", "VIRTUAL_ENV"):
        env.pop(key, None)
    return [python, "-B", "-P", str(Path(__file__).resolve()), module, *args], env


def main():
    module = sys.argv.pop(1)
    if module not in {"plotting", "study_visuals", "report_document", "workflow_jobs"}:
        raise ValueError("Unknown AutoCARP worker")
    # Load only the pure-Python package. Its siblings can contain native
    # extensions built for a different interpreter.
    spec = importlib.util.spec_from_file_location("autocarp", Path(__file__).with_name("__init__.py"))
    package = importlib.util.module_from_spec(spec)
    sys.modules["autocarp"] = package
    spec.loader.exec_module(package)
    runpy.run_module("autocarp." + module, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main()
