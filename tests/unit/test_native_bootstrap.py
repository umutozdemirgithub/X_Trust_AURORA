import unittest
from xtrust.ui.bootstrap import qml_entry

class NativeBootstrapTests(unittest.TestCase):
    def test_qml_entry_exists(self):
        self.assertTrue(qml_entry().is_file())

    def test_qml_entry_declares_window(self):
        self.assertIn("ApplicationWindow", qml_entry().read_text(encoding="utf-8"))
