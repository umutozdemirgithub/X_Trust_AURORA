import unittest
from xtrust.domain.provenance import Snapshot
from xtrust.domain.artifacts import canonical_json, digest

class SourceRoleTests(unittest.TestCase):
    def check(self, method, values, claimed=None, role=True):
        s = Snapshot(canonical_json(dict(columns=['x','y','meta'], rows=[[i,i+1,v] for i,v in enumerate(values)])))
        c = dict(dataset=s.identity,columns=['x','y','meta'],targets=['y'],features=['x'],problem='regression')
        if role:
            c['group_column' if method=='group' else 'time_column']='meta'
        a,b,d=s.row_ids
        p=dict(dataset=s.identity,contract=digest(canonical_json(c)),rows=[a,b,d],train=[a],validation=[b],calibration=[],test=[d],method=method)
        p['groups' if method=='group' else 'timestamps']=dict(zip(s.row_ids,values if claimed is None else claimed))
        return s.verify_split(canonical_json(p),canonical_json(c))
    def test_group_valid(self): self.assertTrue(self.check('group',['a','b','c']))
    def test_group_forged(self): self.assertFalse(self.check('group',['a','a','c'],['a','b','c']))
    def test_group_missing_role(self): self.assertFalse(self.check('group',['a','b','c'],role=False))
    def test_time_valid(self): self.assertTrue(self.check('chronological',[1,2,3]))
    def test_time_forged(self): self.assertFalse(self.check('chronological',[2,1,3],[1,2,3]))
    def test_time_equal_boundary(self): self.assertFalse(self.check('chronological',[1,1,3]))
    def test_time_boolean(self): self.assertFalse(self.check('chronological',[True,2,3],[1,2,3]))
