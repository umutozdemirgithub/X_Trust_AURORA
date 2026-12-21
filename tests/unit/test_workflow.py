import tempfile
import unittest
from pathlib import Path
from xtrust.application.workflow import WorkflowController
from xtrust.infrastructure.store import Store
from xtrust.domain.artifacts import digest
from xtrust.domain.gates import Gate, Scope, Purpose

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(Path(tmp.name)/"registry.db")
        self.root = digest(b"root")
        self.evidence = self.store.put(b"fixture")
        self.controller = WorkflowController(self.store,{Gate.DATA_CONTRACT:lambda b:b==b"fixture",Gate.SPLIT_PLAN:lambda b:b==b"fixture"})
    def test_persistent_chain(self):
        tip = self.controller.append(self.root,(),Gate.DATA_CONTRACT,self.evidence)
        tip = self.controller.append(self.root,tip,Gate.SPLIT_PLAN,self.evidence)
        self.assertEqual(len(self.controller.load(self.root,tip)),2)
        self.controller.authorize(self.root,tip,Scope.TRAIN,Purpose.ANALYSIS)
    def test_skip(self):
        with self.assertRaises(PermissionError):
            self.controller.append(self.root,(),Gate.SPLIT_PLAN,self.evidence)
    def test_missing_validator(self):
        with self.assertRaises(PermissionError):
            WorkflowController(self.store,{}).append(self.root,(),Gate.DATA_CONTRACT,self.evidence)
    def test_stale_validator(self):
        tip = self.controller.append(self.root,(),Gate.DATA_CONTRACT,self.evidence)
        with self.assertRaises(PermissionError):
            WorkflowController(self.store,{}).authorize(self.root,tip,Scope.STRUCTURE,Purpose.ANALYSIS)
    def test_test_denied(self):
        with self.assertRaises(PermissionError):
            self.controller.authorize(self.root,(),Scope.TEST,Purpose.FINAL_EVALUATION)
