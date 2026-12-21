import unittest
from xtrust.domain.consolidated_science import dunn, paired_t_power, histogram_mi, trend, synthetic_preview

class ConsolidatedTests(unittest.TestCase):
    def test_dunn(self):
        r=dunn([[1,2,3],[4,5,6],[7,8,9]])
        self.assertEqual(len(r),3)
        self.assertAlmostEqual(r[1]['z'],-6/(5**.5))
        self.assertTrue(all(v['adjusted_p']>=v['p'] for v in r))
    def test_ties(self):
        with self.assertRaises(ValueError): dunn([[1,1],[1,1],[1,1]])
    def test_power_null(self): self.assertAlmostEqual(paired_t_power(30,0),.05)
    def test_power_increases(self): self.assertGreater(paired_t_power(60,.5),paired_t_power(20,.5))
    def test_mi(self):
        import math
        self.assertAlmostEqual(histogram_mi([[i,i] for i in range(32)],8),math.log(8))
    def test_trend(self): self.assertAlmostEqual(trend([1,3,5,7])['slope'],2)
    def test_preview(self):
        for m in ['Dunn','Power','Mutual information','Trend']: self.assertTrue(synthetic_preview(m)['result'])
    def test_unknown(self):
        with self.assertRaises(ValueError): synthetic_preview('project data')
