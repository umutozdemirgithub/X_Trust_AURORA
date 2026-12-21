import unittest
from xtrust.domain.closure_diagnostics import *
class DiagnosticsTests(unittest.TestCase):
    def test_zero(self): self.assertEqual(zero_mass([0,1,0,2])['zero_fraction'],.5)
    def test_sep(self):
        self.assertGreater(separability([[0,1],[1,0],[9,10],[10,9]],[0,0,1,1]),10)
        with self.assertRaises(ValueError): separability([[0,1],[1,0],[9,10]],[0,1])
    def test_format(self): self.assertEqual(format_audit([' a','','\ufffd']),{'blank':1,'outer_whitespace':1,'replacement_character':1})
    def test_range(self):
        self.assertEqual(range_audit([0,1,2,3],1,2),{'below':1,'above':1,'n':4})
        with self.assertRaises(ValueError): range_audit([1,2],3,1)
    def test_preview(self):
        for m in METHODS: self.assertEqual(preview(m)['method'],m)
