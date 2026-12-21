import unittest
from xtrust.application.synthetic_preview import demo
from xtrust.application.execution_policy import ExecutionPolicy, Operation

class SyntheticPreviewTests(unittest.TestCase):
    def test_histogram(self):
        p=demo('Histogram')['points']; self.assertEqual(sum(v['y'] for v in p),10)
    def test_ecdf(self):
        p=demo('ECDF')['points']; self.assertEqual(p[0]['y'],0); self.assertEqual(p[-1]['y'],1)
        self.assertEqual(p[0]['x'],p[1]['x'])
    def test_kde(self):
        p=demo('KDE')['points']; self.assertEqual(len(p),128); self.assertTrue(all(v['y']>=0 for v in p))
    def test_qq(self):
        p=demo('Normal Q-Q')['points']; self.assertEqual(len(p),5); self.assertEqual(p[-1]['y'],9)
    def test_scatter(self):
        p=demo('Correlation')['points']; self.assertEqual(p[-1],{'x':9,'y':12})
    def test_scope_and_gate(self):
        self.assertIn('NOT PROJECT DATA',demo('KDE')['scope'])
        with self.assertRaises(PermissionError): ExecutionPolicy().authorize(Operation.SCIENTIFIC)
    def test_invalid(self):
        with self.assertRaises(ValueError): demo('unknown')
