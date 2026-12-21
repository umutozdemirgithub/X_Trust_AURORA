import unittest
from unittest.mock import Mock, patch
from xtrust.application.scientific_service import ScientificService, _BranchAnalysisCore

class LegacyGateTests(unittest.TestCase):
    def test_all_production_entrypoints_deny_before_core(self):
        for method, args in [('start', ()), ('advance', ('branch', None, None)), ('training_analysis_rows', ('branch',))]:
            with self.subTest(method=method), patch.object(_BranchAnalysisCore, method) as core:
                service = ScientificService.__new__(ScientificService)
                service._store = Mock()
                with self.assertRaises(PermissionError):
                    getattr(service, method)(*args)
                core.assert_not_called()
                self.assertEqual(service._store.mock_calls, [])
