import unittest
from xtrust.ui.bootstrap import qml_entry

class ThemeHotfixTests(unittest.TestCase):
    def test_no_palette_self_reference(self):
        source = qml_entry().read_text(encoding="utf-8")
        for line in source.splitlines():
            if line.strip().startswith("palette."):
                self.assertNotIn("palette.", line.split(":", 1)[1])

    def test_basic_style_selected(self):
        source = (qml_entry().parent.parent / "bootstrap.py").read_text(encoding="utf-8")
        self.assertIn('QQuickStyle.setStyle("Basic")', source)
