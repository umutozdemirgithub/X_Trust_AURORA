import importlib.util
import tempfile
import unittest
from pathlib import Path

from xtrust.infrastructure.projects import Projects

HAS_QT = importlib.util.find_spec('PySide6') is not None


@unittest.skipUnless(HAS_QT, 'PySide6 not available')
class ProjectBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QCoreApplication
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        from xtrust.ui.project_bridge import ProjectBridge
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.service = Projects(Path(tmp.name) / 'registry')
        self.bridge = ProjectBridge(self.service)

    def test_mode_and_draft_recovery(self):
        from xtrust.ui.project_bridge import ProjectBridge
        self.assertTrue(self.bridge.create('Solar', 'Smart Guided'))
        self.bridge.edit('PV')
        self.assertTrue(self.bridge.autosaveMode('Expert'))
        recovered = ProjectBridge(self.service)
        self.assertEqual(recovered.mode, 'Expert')
        self.assertEqual(recovered.name, 'Solar')
        self.assertEqual(recovered.editName, 'PV')
        self.assertTrue(recovered.hasDraft)

    def test_draft_discard_and_restore(self):
        self.assertTrue(self.bridge.create('Solar', 'Expert'))
        original = self.bridge.revision
        self.bridge.edit('PV')
        self.assertFalse(self.bridge.restore(original))
        self.assertTrue(self.bridge.discardDraft())
        self.assertTrue(self.bridge.restore(original))
        self.assertNotEqual(original, self.bridge.revision)

    def test_failed_mode_change_does_not_change_mode(self):
        self.assertTrue(self.bridge.create('Solar', 'Expert'))
        self.service.save(self.bridge.current['project'], 'Other', 'Expert', self.bridge.revision)
        self.assertFalse(self.bridge.autosaveMode('Automatic'))
        self.assertEqual(self.bridge.mode, 'Expert')
        self.assertIn('STALE', self.bridge.status)

    def test_no_scientific_gate_advancement(self):
        self.assertTrue(self.bridge.create('Solar', 'Automatic'))
        self.assertTrue(all(row['status'] == 'NOT RUN' for row in self.bridge.workflow))
        self.assertEqual([row['module'] for row in self.bridge.workflow if row['navigable']], ['Data Hub'])
        self.assertIn('unavailable', self.bridge.recommendation)
        self.bridge.closeProject()
        self.assertFalse(any(row['navigable'] for row in self.bridge.workflow))

    def test_failed_open_preserves_current_project(self):
        self.assertTrue(self.bridge.create('Solar', 'Automatic'))
        current = self.bridge.revision
        self.assertFalse(self.bridge.open('missing'))
        self.assertEqual(self.bridge.revision, current)
