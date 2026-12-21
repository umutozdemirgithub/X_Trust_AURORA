import unittest
from xtrust.domain.closure_governance import *
class GovernanceTests(unittest.TestCase):
    def test_roles(self): self.assertEqual(roles(['a','b','c'],'b',['a'])['unused'],['c'])
    def test_overlap(self):
        with self.assertRaises(ValueError): roles(['a','b'],'b',['b'])
    def test_email(self): self.assertEqual(pii_flags([{'a':'a@b.invalid','b':2}]),{'a':1})
    def test_redact(self): self.assertEqual(redact([{'a':1,'b':2}],['a']),[{'a':'[REDACTED]','b':2}])
    def test_cycle(self): self.assertEqual(lineage([('a','b'),('b','a')],'a'),['b'])
    def test_binding(self): self.assertNotEqual(binding('a'*64,{'seed':1}),binding('a'*64,{'seed':2}))
    def test_consent(self): self.assertFalse(consent({'license':'x'})['authorization'])
    def test_previews(self):
        for m in METHODS: self.assertEqual(preview(m)['method'],m)
