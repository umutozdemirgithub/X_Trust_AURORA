import unittest
from xtrust.ui.bootstrap import qml_entry

class SignatureTests(unittest.TestCase):
    def setUp(self):
        self.qml = qml_entry().read_text(encoding="utf-8")
    def test_aurora_always_visible(self):
        self.assertNotIn("auroraEnabled", self.qml)
        self.assertNotIn("Ctrl+2", self.qml)
    def test_motion_independent(self):
        self.assertIn("running: window.motionActive", self.qml)
        self.assertIn("!reducedMotion && visible", self.qml)
    def test_multicolor_cards(self):
        self.assertIn("property color cardHue", self.qml)
        self.assertIn("window.hues[index % window.hues.length]", self.qml)
