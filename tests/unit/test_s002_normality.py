import unittest
from xtrust.domain.normality import qq_normal, gaussian_kde, kendall_tau_b

class NormalityTests(unittest.TestCase):
    def test_qq(self):
        p=qq_normal([3,None,1,2]); self.assertEqual([v for _,v in p],[1,2,3]); self.assertAlmostEqual(p[0][0],-p[2][0]); self.assertEqual(p[1][0],0)
    def test_qq_empty(self): self.assertEqual(qq_normal([None]),[])
    def test_kde(self):
        r=gaussian_kde([-1,0,1],128); self.assertGreater(r['bandwidth'],0); p=r['points']; self.assertAlmostEqual(p[0][1],p[-1][1]); self.assertAlmostEqual(sum((b[0]-a[0])*(a[1]+b[1])/2 for a,b in zip(p,p[1:])),1,delta=.01)
    def test_kde_constant(self): self.assertIsNone(gaussian_kde([2,2])['bandwidth'])
    def test_kde_budget(self):
        with self.assertRaises(ValueError): gaussian_kde([1]*10000,256)
    def test_kendall(self):
        self.assertEqual(kendall_tau_b([1,2,3],[3,2,1])['tau_b'],-1)
        self.assertEqual(kendall_tau_b([1,1,2],[1,1,2])['tau_b'],1)
    def test_kendall_ties(self): self.assertAlmostEqual(kendall_tau_b([1,1,2],[1,2,3])['tau_b'],2/(6**.5))
    def test_kendall_missing(self): self.assertEqual(kendall_tau_b([1,None,2],[2,3,4]),dict(n=2,excluded=1,tau_b=1))
    def test_kendall_constant(self): self.assertIsNone(kendall_tau_b([1,1],[2,3])['tau_b'])
    def test_kendall_budget(self):
        with self.assertRaises(ValueError): kendall_tau_b([1]*2001,[2]*2001)
