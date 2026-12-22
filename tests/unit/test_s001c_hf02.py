import unittest
from xtrust.ui.bootstrap import qml_entry
from xtrust.ui.design_tokens import contrast_ratio

class PremiumDesignTests(unittest.TestCase):
    def setUp(self):
        self.qml = qml_entry().read_text(encoding='utf-8')
    def test_persistent_appearance(self):
        for key in ('dark','advisorEnabled'):
            self.assertIn('property alias '+key+': window.'+key, self.qml)
        self.assertIn('readonly property bool reducedMotion: false', self.qml)
        self.assertNotIn('property alias reducedMotion:', self.qml)
    def test_selected_light_contrast(self):
        self.assertGreater(contrast_ratio('#14263E','#CDE9F4'), 4.5)
    def test_scroll_widths(self):
        for name in ('sidebarScroll','workspaceScroll'):
            self.assertIn(name+'.availableWidth',self.qml)
    def test_custom_controls(self):
        self.assertIn('component PremiumButton: Button',self.qml)
        self.assertIn('progress.visualPosition',self.qml)
    def test_no_fake_gpu(self):
        self.assertIn('resourceTelemetry.gpu',self.qml)
