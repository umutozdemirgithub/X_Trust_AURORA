import sqlite3
import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.store import Store
from xtrust.domain.artifacts import digest

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"registry.db"
        self.store = Store(self.path)
    def test_roundtrip(self):
        key = self.store.put(b"data")
        self.assertEqual(Store(self.path).read(key), b"data")
    def test_idempotent(self):
        self.assertEqual(self.store.put(b"a"),self.store.put(b"a"))
    def test_missing_parent(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.put(b"a", [digest(b"missing")])
    def test_lineage_identity(self):
        parent = self.store.put(b"parent")
        self.assertNotEqual(self.store.put(b"a"),self.store.put(b"a",[parent]))
    def test_consumption_persists(self):
        a,b,c,d = [digest(bytes([i])) for i in range(4)]
        self.store.reserve_test(a,b,c)
        with self.assertRaises(sqlite3.IntegrityError):
            Store(self.path).reserve_test(a,b,d)
    def test_invalid_identity(self):
        with self.assertRaises(ValueError):
            self.store.reserve_test("bad","bad","bad")
