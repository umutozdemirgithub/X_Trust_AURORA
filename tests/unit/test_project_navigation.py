import unittest
from xtrust.application.project_navigation import project_navigation

class ProjectNavigationTests(unittest.TestCase):
    def test_no_project(self):
        rows=project_navigation(False)
        self.assertEqual(len(rows),7)
        self.assertFalse(any(r['navigable'] for r in rows))
    def test_loaded(self):
        rows=project_navigation(True)
        self.assertEqual([r['gate'] for r in rows],list(range(1,8)))
        self.assertEqual([r['module'] for r in rows if r['navigable']],['Data Hub'])
        self.assertTrue(all(r['status']=='NOT RUN' for r in rows))
