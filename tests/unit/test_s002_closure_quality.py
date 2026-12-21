import unittest
from xtrust.domain.closure_quality import profile, robust_summary, normality
class QualityTests(unittest.TestCase):
    def test_profile(self):
        r=profile([{'x':1},{'x':1},{'x':None}]); self.assertEqual(r['duplicate_rows'],1); self.assertEqual(r['columns']['x']['missing'],1); self.assertTrue(r['columns']['x']['constant'])
    def test_schema(self):
        with self.assertRaises(ValueError): profile([{'x':1},{'y':2}])
    def test_robust(self):
        self.assertEqual(robust_summary([1,2,3,4,100])['median'],3)
    def test_normality(self):
        self.assertTrue(0<=normality([1,2,3,4,5])['p']<=1)
        with self.assertRaises(ValueError): normality([1,1,1])
