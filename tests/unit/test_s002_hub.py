import unittest
from unittest.mock import Mock
from xtrust.application.data_hub import DataHub, summarize
from xtrust.domain.dataset import Dataset, Role

class HubTests(unittest.TestCase):
    def test_import_blocked_before_registry(self):
        registry = Mock()
        with self.assertRaises(PermissionError):
            DataHub(registry).import_bytes(b'a\n1', 'csv')
        self.assertEqual(registry.mock_calls, [])
    def test_revision_blocked_before_read(self):
        registry = Mock()
        with self.assertRaises(PermissionError):
            DataHub(registry).revise('unknown', (Role.FEATURE,))
        self.assertEqual(registry.mock_calls, [])
    def test_analysis_blocked_before_read(self):
        registry = Mock()
        with self.assertRaises(PermissionError):
            DataHub(registry).analysis('unknown')
        self.assertEqual(registry.mock_calls, [])
    def test_synthetic_summary(self):
        data = Dataset(('id','x','label','secret'), ((1,2,'a',5),(2,None,'b',6),(3,4,'a',7)), (Role.ID,Role.FEATURE,Role.TARGET,Role.SENSITIVE))
        result = summarize(data)
        self.assertEqual(set(result['numeric']), {'x'})
        self.assertEqual(result['numeric']['x']['mean'], 3)
        self.assertEqual(result['numeric']['x']['missing'], 1)
        self.assertEqual(result['version'], data.version_hash)
    def test_empty_summary(self):
        data = Dataset(('x',), (), (Role.FEATURE,))
        self.assertEqual(summarize(data)['numeric'], {})
    def test_invalid_summary(self):
        with self.assertRaises(ValueError): summarize({})
