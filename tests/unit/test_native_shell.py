import unittest
from xtrust.ui.bootstrap import qml_entry
from xtrust.navigation import Mode

class NativeShellSourceTests(unittest.TestCase):
    def test_modes_declared(self):
        self.assertEqual([m.value for m in Mode], ["Automatic", "Smart Guided", "Expert"])
        self.assertIn("appBridge.modes", qml_entry().read_text(encoding="utf-8"))

    def test_unconnected_engine_disclosed(self):
        self.assertIn("scientific engine not connected", qml_entry().read_text(encoding="utf-8"))

    def test_theme_toggle_declared(self):
        self.assertIn("window.dark = !window.dark", qml_entry().read_text(encoding="utf-8"))
