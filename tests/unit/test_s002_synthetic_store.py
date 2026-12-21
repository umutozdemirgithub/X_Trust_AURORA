from contextlib import closing
from unittest.mock import patch
import sqlite3
import tempfile
import unittest
from pathlib import Path
from xtrust.domain.synthetic_store import SyntheticStore

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'fixtures.db'
        self.store = SyntheticStore(self.path)
    def test_persistence(self):
        sha = self.store.save_fixture('baseline')
        self.assertEqual(SyntheticStore(self.path).read(sha), [{'feature': 1, 'target': 0}])
    def test_idempotence(self):
        self.assertEqual(self.store.save_fixture('baseline'), self.store.save_fixture('baseline'))
    def test_versions(self):
        self.assertNotEqual(self.store.save_fixture('baseline'), self.store.save_fixture('revised'))
    def test_unknown(self):
        with self.assertRaises(ValueError): self.store.save_fixture('production')
    def test_tamper(self):
        sha = self.store.save_fixture('baseline')
        with closing(sqlite3.connect(self.path)) as db, db: db.execute('UPDATE snapshots SET payload=?', (b'[]',))
        with self.assertRaises(ValueError): self.store.read(sha)
    def test_missing(self):
        with self.assertRaises(KeyError): self.store.read('0'*64)

    def test_connection_lifecycle(self):
        # Retain connection references so refcount/GC cannot conceal a handle leak.
        connections = []
        connect = sqlite3.connect
        def tracked_connect(*args, **kwargs):
            conn = connect(*args, **kwargs)
            connections.append(conn)
            return conn
        try:
            with patch('xtrust.domain.synthetic_store.sqlite3.connect', side_effect=tracked_connect):
                store = SyntheticStore(self.path)
                sha = store.save_fixture('baseline')
                self.assertEqual(store.read(sha), [{'feature': 1, 'target': 0}])
                with self.assertRaises(KeyError):
                    store.read('0'*64)
            self.assertGreaterEqual(len(connections), 5)
            for conn in connections:
                with self.assertRaises(sqlite3.ProgrammingError):
                    conn.execute('SELECT 1')
            # On Windows this also verifies that no open handle prevents rename.
            moved = self.path.with_suffix('.closed.db')
            self.path.rename(moved)
            moved.rename(self.path)
        finally:
            for conn in connections:
                conn.close()
