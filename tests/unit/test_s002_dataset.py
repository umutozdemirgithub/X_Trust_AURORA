import unittest
from xtrust.domain.dataset import Dataset, Role

class DatasetTests(unittest.TestCase):
    def make(self,rows=((1,1),(2,2),(None,None))):
        return Dataset(('x','y'),rows,(Role.FEATURE,Role.TARGET))
    def test_hash(self):
        a=self.make(); b=Dataset(a.columns,a.rows,(Role.IGNORE,Role.TARGET))
        self.assertEqual(a.data_hash,b.data_hash); self.assertNotEqual(a.version_hash,b.version_hash)
    def test_quality(self):
        q=self.make().quality(); self.assertEqual(q['missing'],{'x':1,'y':1}); self.assertAlmostEqual(q['completeness'],2/3); self.assertEqual(q['target_copy_candidates'],[('x','y')])
    def test_duplicates(self):
        self.assertEqual(self.make(((1,2),(1,2),(True,2))).quality()['duplicate_rows'],1)
    def test_empty(self):
        self.assertIsNone(self.make(()).quality()['completeness'])
    def test_all_missing(self):
        self.assertEqual(self.make(((None,None),)).quality()['target_copy_candidates'],[])
    def test_shape(self):
        with self.assertRaises(ValueError): self.make(((1,),))
    def test_mutability(self):
        with self.assertRaises(ValueError): self.make(([1,2],))
    def test_invalid_values(self):
        for v in (float('nan'),float('inf'),{},10**1000,'a'*4097):
            with self.assertRaises(ValueError): self.make(((v,2),))
    def test_roles(self):
        with self.assertRaises(ValueError): Dataset(('x',),(),('feature',))
    def test_duplicate_columns(self):
        with self.assertRaises(ValueError): Dataset(('x','x'),(),(Role.FEATURE,Role.TARGET))
    def test_budget(self):
        with self.assertRaises(ValueError): self.make(((1,2),)*50001)
