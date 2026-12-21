import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.store import Store
from xtrust.infrastructure.branches import BranchRegistry
from xtrust.application.workflow import WorkflowController
from xtrust.application.branch_workflow import BranchWorkflow
from xtrust.domain.artifacts import digest
from xtrust.domain.gates import Gate, Scope, Purpose

class BranchWorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(Path(tmp.name)/'db.sqlite')
        self.registry = BranchRegistry(self.store)
        self.controller = WorkflowController(self.store, {Gate.DATA_CONTRACT: lambda b: b == b'fixture'})
        self.service = BranchWorkflow(self.registry, self.controller)
        self.branch = self.registry.create(digest(b'root'))
        self.evidence = self.store.put(b'fixture')
    def test_immutable_parent(self):
        child = self.service.advance(self.branch, Gate.DATA_CONTRACT, self.evidence)
        self.assertEqual(len(self.service.snapshot(self.branch)[1]), 0)
        self.assertEqual(len(self.service.snapshot(child)[1]), 1)
    def test_skip(self):
        with self.assertRaises(PermissionError):
            self.service.advance(self.branch, Gate.SPLIT_PLAN, self.evidence)
    def test_unknown_branch(self):
        with self.assertRaises(KeyError):
            self.service.snapshot('missing')
    def test_stale_evidence(self):
        child = self.service.advance(self.branch, Gate.DATA_CONTRACT, self.evidence)
        self.controller.validators.clear()
        with self.assertRaises(PermissionError):
            self.service.authorize(child, Scope.STRUCTURE, Purpose.ANALYSIS)
    def test_test_denied(self):
        with self.assertRaises(PermissionError):
            self.service.authorize(self.branch, Scope.TEST, Purpose.FINAL_EVALUATION)
