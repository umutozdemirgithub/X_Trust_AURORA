import unittest
from pathlib import Path

class DiamondContracts(unittest.TestCase):
    def test_brand(self):
        q = Path('src/xtrust/ui/qml/Main.qml').read_text(encoding='utf-8')
        self.assertIn('component AuroraMark', q)
        self.assertIn('AuroraMark { Layout.preferredWidth', q)
    def test_live_trace(self):
        q = Path('src/xtrust/ui/qml/Main.qml').read_text(encoding='utf-8')
        self.assertIn('samples: resourceTelemetry.cpuHistory', q)
        self.assertIn('samples: resourceTelemetry.ramHistory', q)
    def test_history_bounded(self):
        p = Path('src/xtrust/ui/resource_telemetry.py').read_text(encoding='utf-8')
        self.assertIn('(self._cpu_history + [cpu_value])[-40:]', p)
        self.assertIn('(self._ram_history + [ram_value])[-40:]', p)
