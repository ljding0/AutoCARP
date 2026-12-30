import unittest
from unittest.mock import patch

from autocarp.focus import main, select


class ToolSelection(unittest.TestCase):
    def test_scope(self):
        for intent, mode in [
            ("pace a cell", "paced-analysis"),
            ("I-V voltage clamp", "curve-analysis"),
            ("restitution slope", "curve-analysis"),
            ("Read Vm.igb", "measurements"),
            ("measure tissue pacing", "catalog"),
            ("pace then analyze CSV", "catalog"),
            ("space", "catalog"),
        ]:
            with self.subTest(intent=intent):
                self.assertEqual(select(intent)["mode"], mode)
        self.assertEqual(select("pace", "unsupported")["mode"], "native")
        for m in ("DrouhardRoberge", "tenTusscherPanfilov", "OHara", "Courtemanche"):
            self.assertEqual(select("pace", m)["mode"], "paced-analysis")

    def test_dispatch(self):
        with patch("autocarp.mcp_server.cli") as start:
            main(["--intent", "APD restitution"])
            start.assert_called_once_with(["--curve-analysis"])
            main(["--intent", "organ"])
            start.assert_called_with([])
