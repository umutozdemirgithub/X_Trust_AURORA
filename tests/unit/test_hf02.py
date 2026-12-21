import unittest
from contextlib import closing
from tests.unit import test_trusted
from xtrust.application.scientific_service import _BranchAnalysisCore as ScientificService
from xtrust.domain.artifacts import canonical_json
from xtrust.domain.gates import Gate

class HF02Tests(unittest.TestCase):
    def setUp(self):
        self.f = test_trusted.TrustedTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.service = ScientificService(self.f.store, self.f.root)

    def test_foreign_branch_advance(self):
        other = self.f.store.put(canonical_json(dict(columns=['x','y'],rows=[[9,8]])))
        branch = ScientificService(self.f.store, other).start()
        with self.assertRaises(PermissionError):
            self.service.advance(branch, Gate.DATA_CONTRACT, self.f.c)

    def test_foreign_branch_read(self):
        other = self.f.store.put(canonical_json(dict(columns=['x','y'],rows=[[9,8]])))
        branch = ScientificService(self.f.store, other).start()
        with self.assertRaises(PermissionError):
            self.service.training_analysis_rows(branch)

    def test_noncanonical_snapshot_rejected_on_read(self):
        branch = self.service.start()
        key = self.f.store.put(b'[ ]')
        with closing(self.f.store.connect()) as db, db:
            db.execute('UPDATE branches SET snapshot=? WHERE id=?',(key,branch))
        with self.assertRaises(ValueError):
            self.service.training_analysis_rows(branch)

    def test_nonlist_snapshot_rejected_on_read(self):
        branch = self.service.start()
        key = self.f.store.put(b'{}')
        with closing(self.f.store.connect()) as db, db:
            db.execute('UPDATE branches SET snapshot=? WHERE id=?',(key,branch))
        with self.assertRaises(ValueError):
            self.service.training_analysis_rows(branch)
