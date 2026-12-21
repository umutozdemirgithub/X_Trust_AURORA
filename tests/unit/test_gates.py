import unittest
from xtrust.domain.gates import Gate, GateRecord, Scope, Purpose, verified_prefix, ordinary_access
from xtrust.domain.artifacts import digest

class GateTests(unittest.TestCase):
    def setUp(self):
        self.root = digest(b"root")
        self.first = GateRecord(Gate.DATA_CONTRACT,self.root,digest(b"evidence"),True)
        self.second = GateRecord(Gate.SPLIT_PLAN,self.first.identity,digest(b"split"),True)
    def test_chain(self):
        self.assertEqual(verified_prefix((self.first,self.second),self.root,lambda r: True),2)
    def test_missing_gate(self):
        self.assertEqual(verified_prefix((self.second,),self.root,lambda r: True),0)
    def test_stale_root(self):
        self.assertEqual(verified_prefix((self.first,),digest(b"changed"),lambda r: True),0)
    def test_unverified_evidence(self):
        self.assertEqual(verified_prefix((self.first,),self.root,lambda r: False),0)
    def test_failed_gate(self):
        failed = GateRecord(Gate.DATA_CONTRACT,self.root,digest(b"bad"),False)
        self.assertEqual(verified_prefix((failed,),self.root,lambda r: True),0)
    def test_test_always_denied(self):
        for n in range(8):
            for purpose in Purpose:
                self.assertFalse(ordinary_access(Scope.TEST,purpose,n))
    def test_calibration_denied(self):
        self.assertFalse(ordinary_access(Scope.CALIBRATION,Purpose.CALIBRATION,5))
    def test_train_analysis(self):
        self.assertFalse(ordinary_access(Scope.TRAIN,Purpose.ANALYSIS,1))
        self.assertTrue(ordinary_access(Scope.TRAIN,Purpose.ANALYSIS,2))
    def test_training_gate(self):
        self.assertFalse(ordinary_access(Scope.TRAIN,Purpose.TRAINING,2))
        self.assertTrue(ordinary_access(Scope.TRAIN,Purpose.TRAINING,3))
    def test_validation_not_training(self):
        self.assertFalse(ordinary_access(Scope.VALIDATION,Purpose.TRAINING,7))
    def test_invalid_scope(self):
        self.assertFalse(ordinary_access("TRAIN",Purpose.TRAINING,7))
