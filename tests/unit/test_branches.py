import sqlite3
import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.store import Store
from xtrust.infrastructure.branches import BranchRegistry
from xtrust.domain.artifacts import digest

class BranchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(Path(tmp.name)/'db')
        self.reg = BranchRegistry(self.store)
        self.root, self.a, self.b, self.protocol = [digest(bytes([i])) for i in range(4)]
        self.parent = self.reg.create(self.root)
    def test_overlap_across_branches(self):
        self.reg.reserve_rows(self.parent,[self.a],self.protocol)
        child = self.reg.create(self.root,self.parent)
        with self.assertRaises(sqlite3.IntegrityError):
            BranchRegistry(self.store).reserve_rows(child,[self.a],self.protocol)
    def test_atomic_rollback(self):
        self.reg.reserve_rows(self.parent,[self.a],self.protocol)
        with self.assertRaises(sqlite3.IntegrityError):
            self.reg.reserve_rows(self.parent,[self.b,self.a],self.protocol)
        self.reg.reserve_rows(self.parent,[self.b],self.protocol)
    def test_invalid_rows(self):
        for rows in ([],['bad'],[self.a,self.a]):
            with self.assertRaises(ValueError):
                self.reg.reserve_rows(self.parent,rows,self.protocol)
    def test_wrong_root(self):
        with self.assertRaises(ValueError):
            self.reg.create(self.a,self.parent)
    def test_unknown_branch(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.reg.reserve_rows('missing',[self.a],self.protocol)
