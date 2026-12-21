import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.projects import Projects

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'db'; self.p=Projects(self.path)
    def test_recover(self):
        a=self.p.create('A'); self.p.remember(a['project']); self.assertEqual(Projects(self.path).recover(),a)
    def test_close(self):
        a=self.p.create('A'); self.p.remember(a['project']); self.p.remember(None); self.assertIsNone(Projects(self.path).recover())
    def test_lineage(self):
        a=self.p.create('A'); b=self.p.save(a['project'],'B','Expert',a['revision']); self.assertEqual(self.p.lineage(a['project'])[-1],{'revision':b['revision'],'parent':a['revision']})
    def test_label(self):
        a=self.p.create('A'); self.assertIn(a['revision'][:12],a['label']); self.assertIn('created_utc',a)
