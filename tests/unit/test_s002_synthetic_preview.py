import unittest
from xtrust.application.synthetic_preview import demo, advisor_preview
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

    def test_advisor_scope(self):
        a=advisor_preview('Histogram')
        self.assertIn('NOT PROJECT DATA',a['scope'])
        self.assertEqual(a['provenance'],demo('Histogram')['provenance'])
        self.assertTrue(any('missingness' in m for m in a['messages']))
    def test_advisor_invalid(self):
        with self.assertRaises(ValueError): advisor_preview('unknown')

    def test_overview_counts(self):
        from xtrust.application.synthetic_preview import overview_preview
        p = overview_preview()
        self.assertEqual((p['rows'], p['features'], p['missing']), (6, 1, 1))
        self.assertAlmostEqual(p['completeness'], 11/12)

    def test_overview_provenance_and_roles(self):
        from xtrust.application.synthetic_preview import overview_preview
        p = overview_preview()
        self.assertEqual(p['provenance'], demo('KDE')['provenance'])
        self.assertEqual([c['role'] for c in p['columns']], ['feature','target'])
        self.assertEqual(p['columns'][0]['median'], 2)
        self.assertIn('NOT PROJECT DATA', p['scope'])
