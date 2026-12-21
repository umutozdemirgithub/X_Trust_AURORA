import unittest
from xtrust.domain.closure_operations import *
class OperationsTests(unittest.TestCase):
    def test_search(self):
        self.assertEqual(catalog_search([{'id':'a','name':'Solar','tags':['PV']}],'solar pv'),['a'])
    def test_readiness(self):
        self.assertEqual(readiness([{'x':None}])['status'],'REVIEW')
        with self.assertRaises(ValueError): readiness([{'x':1},{'y':2}])
    def test_source(self):
        self.assertEqual(source_fingerprint('synthetic',b'a')['bytes'],1)
        with self.assertRaises(ValueError): source_fingerprint('real',b'a')
    def test_queue(self):
        self.assertEqual(event_summary(queue_simulation(['a','b']))['SIMULATED'],2)
        with self.assertRaises(ValueError): queue_simulation(['a','a'])
    def test_health(self):
        self.assertTrue(advisor_health()['production_blocked'])
        self.assertEqual(advisor_health()['tabs'],72)
    def test_previews(self):
        for m in METHODS: self.assertEqual(preview(m)['method'],m)
