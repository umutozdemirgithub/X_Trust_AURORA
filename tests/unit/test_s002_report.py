import unittest
from unittest.mock import Mock
from xtrust.application.scientific_report import preview, report, ScientificReports
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.artifacts import canonical_json, digest

class ReportTests(unittest.TestCase):
    def setUp(self):
        self.data = Dataset(('x','y','secret'), ((1,1,99),(2,2,98),(None,3,97),(2,2,98)), (Role.FEATURE,Role.TARGET,Role.SENSITIVE))
    def test_digest(self):
        r=report(self.data)
        self.assertEqual(r['sha256'],digest(canonical_json(r['payload'])))
        self.assertEqual(r,report(self.data))
    def test_advice(self):
        a=report(self.data)['payload']['advice']
        self.assertIn('REVIEW_MISSINGNESS_BEFORE_IMPUTATION',a)
        self.assertIn('REVIEW_DUPLICATES_BEFORE_SPLIT',a)
    def test_preview(self):
        r=preview(self.data,'x',compare='y')
        self.assertEqual(sum(r['distribution']['counts']),3)
        self.assertEqual(r['association']['n'],3)
    def test_sensitive(self):
        with self.assertRaises(ValueError): preview(self.data,'secret')
    def test_blocked(self):
        registry=Mock()
        with self.assertRaises(PermissionError): ScientificReports(registry).generate('x')
        self.assertEqual(registry.mock_calls,[])
    def test_empty(self):
        d=Dataset(('x',),(),(Role.FEATURE,))
        self.assertIn('EMPTY_DATASET',report(d)['payload']['advice'])
