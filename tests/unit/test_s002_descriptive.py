import unittest
from xtrust.domain.descriptive import describe
from xtrust.application.execution_policy import ExecutionPolicy, Operation

class DescriptiveTests(unittest.TestCase):
    def test_reference(self):
        r=describe([1,2,3,4,None]); self.assertEqual(r['mean'],2.5); self.assertEqual(r['q1'],1.75); self.assertEqual(r['q3'],3.25); self.assertAlmostEqual(r['sample_std'],1.2909944487); self.assertEqual(r['missing'],1)
    def test_empty(self):
        self.assertIsNone(describe([None])['mean'])
    def test_single(self):
        self.assertIsNone(describe([2])['sample_std'])
    def test_outlier(self):
        self.assertEqual(describe([1,1,1,1,100])['iqr_outliers'],1)
    def test_invalid(self):
        for x in [True,'1',float('nan'),float('inf'),10**400]:
            with self.subTest(x=x), self.assertRaises(ValueError): describe([x])
    def test_bound(self):
        with self.assertRaises(ValueError): describe([0]*100001)
    def test_gate(self):
        with self.assertRaises(PermissionError): ExecutionPolicy().authorize(Operation.SCIENTIFIC)
