import unittest
from xtrust.domain.closure_multivariate import *
class MultiTests(unittest.TestCase):
    def test_target(self):
        self.assertAlmostEqual(feature_target([[1,2],[2,4],[3,6]])[0],1)
        with self.assertRaises(ValueError): feature_target([[1,2],[1,4],[1,6]])
    def test_cluster(self):
        self.assertGreater(cluster_tendency([[0,0],[0,1],[1,0],[10,10],[10,11],[11,10]]),.8)
        with self.assertRaises(ValueError): cluster_tendency([[0,0],[1,1]],2)
    def test_screen(self):
        self.assertEqual(stationarity_screen(list(range(10)))['mean_shift'],5)
    def test_rgb(self):
        self.assertEqual(image_profile([[[10,20,30]]])['rgb_mean'],[10,20,30])
        with self.assertRaises(ValueError): image_profile([[[256,0,0]]])
    def test_preview(self):
        for m in METHODS: self.assertEqual(preview(m)['method'],m)
