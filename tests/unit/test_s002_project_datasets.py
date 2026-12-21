import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.projects import Projects
from xtrust.infrastructure.project_datasets import ProjectDatasets
from xtrust.domain.dataset import Dataset, Role


class ProjectDatasetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.projects = Projects(Path(tmp.name) / 'test.db')
        self.links = ProjectDatasets(self.projects)
        self.a = self.projects.create('A')
        self.b = self.projects.create('B')
        self.key = self.links.registry.put(Dataset(('x',), ((1,),), (Role.FEATURE,)))

    def test_project_scope_and_idempotence(self):
        for _ in range(2):
            self.links._attach(self.a['project'], self.a['revision'], self.key)
        self.assertEqual(self.links.list_keys(self.a['project'], self.a['revision']), (self.key,))
        self.assertEqual(self.links.list_keys(self.b['project'], self.b['revision']), ())

    def test_wrong_revision(self):
        with self.assertRaises(ValueError):
            self.links._attach(self.a['project'], self.b['revision'], self.key)

    def test_non_dataset(self):
        with self.assertRaises(ValueError):
            self.links._attach(self.a['project'], self.a['revision'], self.a['revision'])

    def test_public_gate(self):
        with self.assertRaises(PermissionError):
            self.links.attach(self.a['project'], self.a['revision'], self.key)
        self.assertEqual(self.links.list_keys(self.a['project'], self.a['revision']), ())

    def test_reopen(self):
        self.links._attach(self.a['project'], self.a['revision'], self.key)
        reopened = ProjectDatasets(Projects(self.projects.store.path))
        self.assertEqual(reopened.list_keys(self.a['project'], self.a['revision']), (self.key,))
