import unittest
from pathlib import Path
class UltimateContracts(unittest.TestCase):
    def test_row_wrap_connector(self):
        self.assertIn('anchors.top: parent.bottom; anchors.right: parent.right', Path('src/xtrust/ui/qml/Main.qml').read_text())
    def test_export_guard(self):
        s=Path('src/xtrust/ui/qml/ScientificPlot.qml').read_text()
        self.assertIn('if (!plot.verified) return',s)
        self.assertIn('result.saveToFile(target)',s)
    def test_reset(self):
        self.assertIn('onClicked: { plot.zoom = 1; plot.panX = 0; plot.panY = 0 }',Path('src/xtrust/ui/qml/ScientificPlot.qml').read_text())
