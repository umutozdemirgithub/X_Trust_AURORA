import unittest
from tests.unit import test_trusted
from xtrust.application.scientific_service import _BranchAnalysisCore as ScientificService
from xtrust.domain.artifacts import canonical_json
from xtrust.domain.gates import Gate, Scope, Purpose, GateRecord


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = test_trusted.TrustedTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f = self.fixture
        self.service = ScientificService(self.f.store, self.f.root)

    def test_train_only(self):
        a = self.service.start()
        b = self.service.advance(a, Gate.DATA_CONTRACT, self.f.c)
        c = self.service.advance(b, Gate.SPLIT_PLAN, self.f.store.put(canonical_json(self.f.plan)))
        self.assertEqual(self.service.training_analysis_rows(c), ((1, 2),))
        with self.assertRaises(PermissionError):
            self.service.training_analysis_rows(b)

    def test_forged_repeated_gate(self):
        tip = self.f.chain()
        first = self.f.w.load(self.f.root, tip)[0]
        fake = GateRecord(Gate.DATA_CONTRACT, first.identity, self.f.c, True)
        key = self.f.store.put(canonical_json(dict(gate=1, dependency=fake.dependency, evidence=fake.evidence, passed=True)))
        with self.assertRaises(PermissionError):
            self.f.w.authorize(self.f.root, (*tip, key), Scope.TRAIN, Purpose.ANALYSIS)

    def test_unknown_branch(self):
        with self.assertRaises(KeyError):
            self.service.training_analysis_rows('unknown')
