import unittest
from xtrust.application.closure_readiness import readiness
from xtrust.application.isolation_qualification import Probe

class ClosureReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tabs=tuple('tab-'+str(i) for i in range(72))
        self.args=dict(expected_tabs=self.tabs,tested_tabs={},gate_prefix=0,isolation_observations={})
    def test_missing(self):
        r=readiness(**self.args)
        self.assertEqual(len(r.missing_tabs),72)
        self.assertEqual(r.missing_gates,tuple(range(1,8)))
    def test_navigation_not_implicit_acceptance(self):
        self.args['tested_tabs']={self.tabs[0]:True,self.tabs[1]:False}
        self.assertEqual(len(readiness(**self.args).missing_tabs),71)
    def test_unknown_tab(self):
        self.args['tested_tabs']={'unknown':True}
        with self.assertRaises(ValueError):readiness(**self.args)
    def test_bool_gate_rejected(self):
        self.args['gate_prefix']=True
        with self.assertRaises(ValueError):readiness(**self.args)
    def test_no_authorization_even_complete(self):
        self.args.update(tested_tabs=dict.fromkeys(self.tabs,True),gate_prefix=7,isolation_observations={p.value:True for p in Probe},independent_isolation_verified=True)
        r=readiness(**self.args)
        self.assertEqual(r.scientific_access,'BLOCKED')
        self.assertEqual(r.blockers,('PRODUCTION_AUTHORIZATION_NOT_IMPLEMENTED',))
    def test_failed_probe_not_overridden(self):
        self.args.update(isolation_observations={p.value:p is not Probe.NETWORK_DENIED for p in Probe},independent_isolation_verified=True)
        self.assertIn('INDEPENDENT_OS_ISOLATION',readiness(**self.args).blockers)

    def test_deferred_missing_advanced(self):
        from xtrust.application.closure_readiness import DEFERRED_PROBES
        self.args.update(defer_advanced_isolation=True, isolation_observations={p.value:True for p in Probe if p.value not in DEFERRED_PROBES})
        r=readiness(**self.args)
        self.assertEqual(r.deferred_probes,DEFERRED_PROBES)
        self.assertNotIn('INDEPENDENT_OS_ISOLATION',r.blockers)
        self.assertEqual(r.scientific_access,'BLOCKED')
    def test_deferral_does_not_hide_failure(self):
        self.args.update(defer_advanced_isolation=True,isolation_observations={p.value:p is not Probe.NETWORK_DENIED for p in Probe})
        self.assertIn('OBSERVED_ADVANCED_ISOLATION_FAILURE',readiness(**self.args).blockers)
    def test_deferral_keeps_core_probes(self):
        self.args.update(defer_advanced_isolation=True)
        self.assertIn('INDEPENDENT_OS_ISOLATION',readiness(**self.args).blockers)
