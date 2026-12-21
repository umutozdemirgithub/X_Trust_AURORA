import unittest
from xtrust.ui.bootstrap import qml_entry

class NativeShellSourceTests(unittest.TestCase):
    def test_modes_declared(self):
        source = qml_entry().read_text(encoding="utf-8")
        for mode in ("Automatic", "Smart Guided", "Expert"):
            self.assertIn(mode, source)

    def test_unconnected_engine_disclosed(self):
        self.assertIn("scientific engine not connected", qml_entry().read_text(encoding="utf-8"))

    def test_theme_toggle_declared(self):
        self.assertIn("window.dark = !window.dark", qml_entry().read_text(encoding="utf-8"))
