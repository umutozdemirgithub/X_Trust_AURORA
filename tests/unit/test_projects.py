from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.projects import Projects

class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'projects.db'; self.p=Projects(self.path)
    def test_persistence(self):
        a=self.p.create('Solar'); self.assertEqual(Projects(self.path).open(a['project']),a)
    def test_save_restore(self):
        a=self.p.create('Solar'); b=self.p.save(a['project'],'PV','Expert',a['revision']); c=self.p.restore(a['project'],a['revision'],b['revision']); self.assertEqual(c['name'],'Solar'); self.assertEqual(len(self.p.history(a['project'])),3)
    def test_stale(self):
        a=self.p.create('Solar'); self.p.save(a['project'],'PV','Expert',a['revision'])
        with self.assertRaises(ValueError): self.p.save(a['project'],'stale','Expert',a['revision'])
    def test_invalid(self):
        for name,mode in [('', 'Expert'),('a','bad'),('a\nX','Expert')]:
            with self.assertRaises(ValueError): self.p.create(name,mode)
    def test_isolation(self):
        a=self.p.create('A'); b=self.p.create('B')
        with self.assertRaises(ValueError): self.p.restore(a['project'],b['revision'],a['revision'])
    def test_tamper(self):
        a=self.p.create('A')
        with closing(self.p.store.connect()) as db, db: db.execute('UPDATE artifacts SET payload=? WHERE id=?',(b'bad',a['revision']))
        with self.assertRaises(ValueError): self.p.open(a['project'])
