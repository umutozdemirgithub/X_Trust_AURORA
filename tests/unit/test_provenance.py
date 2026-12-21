import unittest
from xtrust.domain.provenance import Snapshot
from xtrust.domain.artifacts import canonical_json, digest

class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = Snapshot(canonical_json({'columns':['x','y'],'rows':[[1,2],[3,4],[5,6]]}))
        self.contract = dict(dataset=self.snapshot.identity,columns=['x','y'],targets=['y'],features=['x'],problem='regression')
        a,b,c=self.snapshot.row_ids
        self.plan=dict(dataset=self.snapshot.identity,contract=digest(canonical_json(self.contract)),rows=[a,b,c],train=[a],validation=[b],calibration=[],test=[c],method='random')
    def verify(self):
        return self.snapshot.verify_split(canonical_json(self.plan),canonical_json(self.contract))
    def test_valid(self):
        self.assertTrue(self.verify())
    def test_wrong_dataset(self):
        self.contract['dataset']=digest(b'other')
        self.assertFalse(self.verify())
    def test_wrong_contract(self):
        self.plan['contract']=digest(b'other')
        self.assertFalse(self.verify())
    def test_fabricated_row(self):
        self.plan['rows'][2]=self.plan['test'][0]=digest(b'fake')
        self.assertFalse(self.verify())
    def test_group_not_trusted(self):
        self.plan.update(method='group',groups={r:r for r in self.plan['rows']})
        self.assertFalse(self.verify())
    def test_row_identity_column_order(self):
        other=Snapshot(canonical_json({'columns':['y','x'],'rows':[[2,1]]}))
        self.assertEqual(other.row_ids[0],self.snapshot.row_ids[0])
    def test_duplicate_identity(self):
        other=Snapshot(canonical_json({'columns':['x','y'],'rows':[[1,2],[1,2]]}))
        self.assertEqual(other.row_ids[0],other.row_ids[1])
