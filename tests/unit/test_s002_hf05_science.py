import unittest
import numpy as np
from xtrust.domain.advanced_science import omnibus, robust_scores, mahalanobis, correlation, pca, spectrum

class AdvancedScienceTests(unittest.TestCase):
    def test_anova(self):
        self.assertAlmostEqual(omnibus([[1,2,3],[4,5,6],[7,8,9]])['statistic'],27)
    def test_welch(self):
        self.assertLess(omnibus([[1,2,3],[4,5,6],[7,8,9]],'welch-anova')['p_value'],.05)
    def test_kruskal(self):
        self.assertAlmostEqual(omnibus([[1,2,3],[4,5,6],[7,8,9]],'kruskal')['statistic'],7.2)
    def test_friedman(self):
        self.assertAlmostEqual(omnibus([[1,2,3],[2,3,4],[3,4,5]],'friedman')['statistic'],6)
    def test_friedman_shape(self):
        with self.assertRaises(ValueError): omnibus([[1,2],[2,3,4],[3,4]],'friedman')
    def test_robust(self):
        self.assertAlmostEqual(robust_scores([[1],[2],[3]])[0][0],-.6744897501960817)
    def test_zero_mad(self):
        with self.assertRaises(ValueError): robust_scores([[1],[1],[1]])
    def test_mahalanobis(self):
        self.assertTrue(np.allclose(mahalanobis([[1],[2],[3]]),[1,0,1]))
    def test_singular(self):
        with self.assertRaises(ValueError): mahalanobis([[1,2],[2,4],[3,6]])
    def test_correlations(self):
        for method in ('pearson','spearman','kendall'):
            self.assertAlmostEqual(correlation([[1,3],[2,2],[3,1]],method)[0][1],-1)
    def test_pca(self):
        self.assertAlmostEqual(pca([[1,2],[2,4],[3,6]],1)['explained_ratio'][0],1)
    def test_fft(self):
        x=np.sin(2*np.pi*8*np.arange(128)/128).tolist(); r=spectrum(x,128,'fft')
        self.assertAlmostEqual(r['values'][8],1)
    def test_welch_psd(self):
        x=np.sin(2*np.pi*8*np.arange(128)/128).tolist(); r=spectrum(x,128,segment=128)
        self.assertEqual(r['frequency'][np.argmax(r['values'])],8)
    def test_invalid_matrix(self):
        with self.assertRaises(ValueError): pca([[1],[2],[float('nan')]],1)
