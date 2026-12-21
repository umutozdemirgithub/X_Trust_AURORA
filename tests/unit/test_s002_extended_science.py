import unittest
import numpy as np
from scipy import signal, stats
from xtrust.domain.extended_science import autocorrelation,partial_autocorrelation,stft,coherence,vif,partial_correlation,tukey

class ExtendedScienceTests(unittest.TestCase):
    def test_acf(self):
        np.testing.assert_allclose(autocorrelation([1,2,3,4],2),[1,.25,-.3])
    def test_pacf(self):
        a=partial_autocorrelation([1,3,2,5,4,7,6,8],2); self.assertAlmostEqual(a[1],autocorrelation([1,3,2,5,4,7,6,8],2)[1])
    def test_stft(self):
        x=np.sin(2*np.pi*np.arange(256)/8).tolist(); r=stft(x,128,64); self.assertEqual(r['frequency'][np.argmax(np.mean(r['magnitude'],axis=1))],16)
    def test_coherence(self):
        x=np.random.default_rng(3).normal(size=256).tolist(); np.testing.assert_allclose(coherence(x,x,128,64)['values'],1)
    def test_vif(self):
        x=[[1,1],[1,-1],[-1,1],[-1,-1]]; np.testing.assert_allclose(vif(x),[1,1])
    def test_partial(self):
        x=[[1,1],[1,-1],[-1,1],[-1,-1]]; np.testing.assert_allclose(partial_correlation(x),np.eye(2))
    def test_tukey(self):
        g=[[1,2,3],[3,4,5],[6,7,8]]; r=tukey(g); self.assertEqual(len(r['comparisons']),3); self.assertAlmostEqual(r['comparisons'][0]['p_adjusted'],stats.tukey_hsd(*g).pvalue[0,1])
    def test_constant(self):
        with self.assertRaises(ValueError): autocorrelation([1,1,1],1)
    def test_collinear(self):
        with self.assertRaises(ValueError): vif([[1,2],[2,4],[3,6]])
    def test_coherence_budget(self):
        with self.assertRaises(ValueError): coherence([1,2,3,4],[1,2,3,4],1,4)
