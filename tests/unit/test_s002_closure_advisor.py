import unittest
from xtrust.domain.closure_advisor import advise, MODES
from xtrust.domain.closure_inventory import coverage_inventory

class ClosureAdvisorTests(unittest.TestCase):
    def test_all_tabs_all_modes_fail_closed(self):
        for row in coverage_inventory():
            for mode in MODES:
                result = advise(row['module'], row['tab'], mode)
                self.assertEqual(result['production_access'], 'BLOCKED')
                self.assertFalse(result['auto_execute'])
                self.assertTrue(result['requires_confirmation'])
    def test_expert_no_recommendation(self):
        result = advise('Anomaly Lab','Multivariate Structural Anomalies','Expert')
        self.assertEqual(result['suggested_methods'], ())
        self.assertIn('Isolation Forest', result['available_demonstrations'])
    def test_guided_suggestion(self):
        result = advise('Anomaly Lab','Multivariate Structural Anomalies','Smart Guided')
        self.assertEqual(result['suggested_methods'], ('Isolation Forest',))
    def test_invalid(self):
        with self.assertRaises(ValueError): advise('x','y','Automatic')
        with self.assertRaises(ValueError): advise('x','y','unsafe')
