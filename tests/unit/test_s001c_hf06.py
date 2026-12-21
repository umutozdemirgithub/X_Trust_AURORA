import unittest
from pathlib import Path
class PlatinumContracts(unittest.TestCase):
    def setUp(self): self.qml=Path('src/xtrust/ui/qml/Main.qml').read_text(encoding='utf-8')
    def test_vector_paths(self): self.assertIn('component ModuleGlyph: Canvas',self.qml)
    def test_gate_connectors(self): self.assertIn('anchors.left: parent.right; anchors.verticalCenter: parent.verticalCenter',self.qml)
    def test_larger_telemetry(self): self.assertIn('Layout.preferredWidth: 68; Layout.preferredHeight: 26; samples: resourceTelemetry.cpuHistory',self.qml)
