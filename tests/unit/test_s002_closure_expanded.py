import unittest
from xtrust.domain.closure_expanded import *
class ExpandedTests(unittest.TestCase):
    def test_shape(self): self.assertEqual(shape([-1,0,1])['skew'],0)
    def test_constant_shape(self):
        with self.assertRaises(ValueError): shape([1,1,1])
    def test_imbalance(self): self.assertEqual(imbalance(['a','a','b'])['ratio'],2)
    def test_invalid_labels(self):
        with self.assertRaises(ValueError): imbalance([1,2])
    def test_gaps(self): self.assertEqual(temporal_gaps([0,1,2,6,7])['gap_indices'],[2])
    def test_unsorted(self):
        with self.assertRaises(ValueError): temporal_gaps([1,0,2])
    def test_quasi(self): self.assertTrue(quasi_constant([1]*19+[2])['flag'])
    def test_text(self): self.assertEqual(text_profile(['A b','b'])['vocabulary'],2)
    def test_overlap(self): self.assertEqual(leakage_overlap(['a'],['a','b'])['overlap_count'],1)
    def test_disjoint(self): self.assertEqual(leakage_overlap(['a'],['b'])['overlap_count'],0)
    def test_all_previews(self):
        for m in METHODS: self.assertEqual(preview(m)['method'],m)
