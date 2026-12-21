import unittest
from xtrust.domain.hypothesis_tests import compare_samples

class HF04Inference(unittest.TestCase):
    def test_welch(self):
        from scipy.stats import ttest_ind
        a,b=[1,2,4,5],[4,6,8,9]
        self.assertAlmostEqual(compare_samples(a,b)['p_value'],ttest_ind(a,b,equal_var=False).pvalue)
    def test_paired(self):
        self.assertLess(compare_samples([1,2,3,4],[3,5,5,7],method='paired-t')['p_value'],.05)
    def test_rank(self):
        self.assertLess(compare_samples([1,2,3,4,5],[6,7,8,9,10],method='mann-whitney')['p_value'],.05)
    def test_wilcoxon(self):
        self.assertGreaterEqual(compare_samples([1,2,3,4,5],[2,4,6,8,10],method='wilcoxon')['p_value'],0)
    def test_invalid(self):
        for kwargs in ({'method':'bad'},{'alpha':0},{'method':'paired-t'}):
            with self.assertRaises(ValueError): compare_samples([1,2],[3,4,5],**kwargs)
    def test_degenerate(self):
        with self.assertRaises(ValueError): compare_samples([1,2],[1,2],method='wilcoxon')
