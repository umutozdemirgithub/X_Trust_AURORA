import unittest
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.dataset_contract import bind_contract, plan_split
from xtrust.domain.train_capsule import create_capsule, decode_capsule

class ProjectionLeakageTests(unittest.TestCase):
    def capsule(self, rows):
        data = Dataset(('x','y','id'), tuple(rows), (Role.FEATURE,Role.TARGET,Role.ID))
        kinds = (Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
        plan = plan_split(data,bind_contract(data,kinds),[0],[1],[2],method='random')
        return create_capsule(data,kinds,plan)
    def test_train_validation(self):
        with self.assertRaises(PermissionError): self.capsule([(1,2,'a'),(1,2,'b'),(3,4,'c')])
    def test_train_test(self):
        with self.assertRaises(PermissionError): self.capsule([(1,2,'a'),(3,4,'b'),(1,2,'c')])
    def test_validation_test(self):
        with self.assertRaises(PermissionError): self.capsule([(3,4,'a'),(1,2,'b'),(1,2,'c')])
    def test_distinct(self):
        raw,sha=self.capsule([(1,2,'a'),(3,4,'b'),(5,6,'c')])
        data,_,_=decode_capsule(raw,sha)
        self.assertEqual(data.rows,((1,2),))
        self.assertEqual(data.columns,('x','y'))
