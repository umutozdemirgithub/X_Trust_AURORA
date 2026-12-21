import unittest
from xtrust.domain.distribution import distribution, association

class DistributionTests(unittest.TestCase):
    def test_histogram(self):
        r=distribution([0,1,2,3,4,None],2)
        self.assertEqual(r['counts'],[2,3]); self.assertEqual(r['edges'],[0,2,4])
    def test_ecdf_ties(self):
        self.assertEqual(distribution([1,1,2])['ecdf'],[(1,2/3),(2,1)])
    def test_constant(self):
        r=distribution([2,2]); self.assertEqual(r['counts'],[2]); self.assertIsNone(r['z_outliers']); self.assertEqual(r['mad'],0)
    def test_empty(self):
        self.assertEqual(distribution([None])['counts'],[])
    def test_invalid_bins(self):
        for b in (0,257,True,1.5):
            with self.assertRaises(ValueError): distribution([1],b)
    def test_mad(self):
        self.assertEqual(distribution([1,2,3,4,100])['mad'],1)
    def test_pairs(self):
        r=association([1,2,None,3],[3,2,5,1]); self.assertEqual(r['n'],3); self.assertEqual(r['excluded'],1); self.assertAlmostEqual(r['pearson'],-1); self.assertAlmostEqual(r['spearman'],-1)
    def test_tied_ranks(self):
        self.assertAlmostEqual(association([1,1,2,3],[2,2,4,6])['spearman'],1)
    def test_undefined(self):
        self.assertIsNone(association([1,1],[2,3])['pearson'])
    def test_mismatch(self):
        with self.assertRaises(ValueError): association([1],[1,2])
