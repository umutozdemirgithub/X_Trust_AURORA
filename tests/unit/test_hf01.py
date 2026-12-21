import unittest
from tests.unit import test_branch_workflow
from xtrust.domain.artifacts import canonical_json
from xtrust.domain.gates import Gate

class HardeningTests(unittest.TestCase):
    def setUp(self):
        self.f = test_branch_workflow.BranchWorkflowTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.child = self.f.service.advance(self.f.branch, Gate.DATA_CONTRACT, self.f.evidence)
    def test_fork_inherits_snapshot(self):
        child = self.f.registry.create(self.f.service.snapshot(self.child)[0], self.child)
        self.assertEqual(self.f.service.snapshot(child), self.f.service.snapshot(self.child))
    def test_truncation_denied(self):
        root, _ = self.f.service.snapshot(self.child)
        with self.assertRaises(ValueError):
            self.f.registry.create(root, self.child, self.f.store.put(canonical_json([])))
    def test_root_injection_denied(self):
        root, tip = self.f.service.snapshot(self.child)
        with self.assertRaises(ValueError):
            self.f.registry.create(root, snapshot=self.f.store.put(canonical_json(tip), tip))
    def test_replacement_denied(self):
        root, tip = self.f.service.snapshot(self.child)
        import json
        item = json.loads(self.f.store.read(tip[0]))
        item['evidence'] = self.f.store.put(b'other')
        replacement = self.f.store.put(canonical_json(item))
        with self.assertRaises(ValueError):
            self.f.registry.create(root, self.child, self.f.store.put(canonical_json([replacement]), [replacement]))
