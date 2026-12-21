import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from xtrust.domain.dataset import Dataset, Role
from xtrust.infrastructure.store import Store
from xtrust.infrastructure.dataset_registry import DatasetRegistry

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'registry.db'
        self.store = Store(self.path)
        self.registry = DatasetRegistry(self.store)
        self.data = Dataset(('id','x'), (('001',1),('002',None)), (Role.ID,Role.FEATURE))
    def test_reopen(self):
        key = self.registry.put(self.data)
        self.assertEqual(DatasetRegistry(Store(self.path)).read(key), self.data)
    def test_idempotent(self):
        self.assertEqual(self.registry.put(self.data),self.registry.put(self.data))
    def test_lineage(self):
        parent = self.registry.put(self.data)
        changed = Dataset(self.data.columns,self.data.rows,(Role.ID,Role.TARGET))
        child = self.registry.put(changed,parent)
        self.assertNotEqual(child,parent)
        with closing(self.store.connect()) as db:
            self.assertEqual(self.store.parents(db,child),[parent])
        self.assertEqual(self.registry.read(parent),self.data)
        self.assertEqual(self.registry.read(child),changed)
    def test_missing_parent(self):
        with self.assertRaises(KeyError): self.registry.put(self.data,'0'*64)
    def test_non_dataset(self):
        key = self.store.put(b'{}')
        with self.assertRaises(ValueError): self.registry.read(key)
        with self.assertRaises(ValueError): self.registry.put(self.data,key)
    def test_corruption(self):
        key = self.registry.put(self.data)
        with closing(self.store.connect()) as db, db:
            db.execute('UPDATE artifacts SET payload=? WHERE id=?',(b'{}',key))
        with self.assertRaises(ValueError): self.registry.read(key)
