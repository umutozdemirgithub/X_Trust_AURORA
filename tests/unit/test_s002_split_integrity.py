import unittest
from dataclasses import replace
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.dataset_contract import bind_contract, plan_split, require_train_only

class SplitIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.data = Dataset(('x',), tuple((i,) for i in range(6)), (Role.FEATURE,))
        self.contract = bind_contract(self.data, (Kind.INTEGER,))
        self.plan = plan_split(self.data, self.contract, (0,1), (2,3), (4,5), method='random')
    def test_modified_train(self):
        with self.assertRaises(PermissionError):
            require_train_only(self.data, replace(self.plan, train=(0,4), test=(1,5)), self.contract, (4,))
    def test_invalid_partition(self):
        with self.assertRaises(PermissionError):
            require_train_only(self.data, replace(self.plan, train=(0,1,4)), self.contract, (4,))
    def test_fake_trust(self):
        with self.assertRaises(PermissionError):
            require_train_only(self.data, replace(self.plan, trusted=True), self.contract, (0,))
    def test_hash_tamper(self):
        with self.assertRaises(PermissionError):
            require_train_only(self.data, replace(self.plan, split_hash='0'*64), self.contract, (0,))
