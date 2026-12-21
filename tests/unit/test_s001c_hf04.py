import unittest
from xtrust.ui.bootstrap import qml_entry

class EliteDesignTests(unittest.TestCase):
    def setUp(self):
        self.qml = qml_entry().read_text(encoding='utf-8')
    def test_theme_popup(self):
        self.assertIn('popup: Popup', self.qml)
        self.assertIn('mode.delegateModel', self.qml)
    def test_module_filter(self):
        self.assertIn('window.moduleQuery.toLowerCase()', self.qml)
    def test_gate_cards(self):
        self.assertIn('SCIENTIFIC VALIDATION PIPELINE', self.qml)
        self.assertIn('modelData.status', self.qml)
    def test_advisor_truthful(self):
        self.assertIn('No verified recommendations', self.qml)
