import unittest
from xtrust.domain.closure_hub import snapshot, snapshot_diff, synthetic_hub, METHODS

class ClosureHubTests(unittest.TestCase):
    def test_hash_canonical(self):
        self.assertEqual(snapshot([{'a':1,'b':2}]),snapshot([{'b':2,'a':1}]))
        self.assertNotEqual(snapshot([1]),snapshot([2]))
    def test_diff(self):
        self.assertEqual(snapshot_diff([1,2],[1,3])['changed_rows'],[1])
        with self.assertRaises(ValueError): snapshot_diff([1],[1,2])
    def test_methods(self):
        for method in METHODS: self.assertEqual(synthetic_hub(method)['method'],method)
        with self.assertRaises(ValueError): synthetic_hub('unknown')
    def test_schema(self):
        from xtrust.domain.closure_hub import validate_integer_schema
        self.assertTrue(validate_integer_schema([{'x':1}], {'x':'integer'})['valid'])
        self.assertFalse(validate_integer_schema([{'x':True}, {'y':1}], {'x':'integer'})['valid'])
    def test_schema_delta(self):
        from xtrust.domain.closure_hub import schema_delta
        self.assertTrue(schema_delta({'x':'integer'}, {'x':'float'})['breaking'])
        self.assertFalse(schema_delta({'x':'integer'}, {'x':'integer','y':'float'})['breaking'])
    def test_audit_chain(self):
        from xtrust.domain.closure_hub import audit_chain
        a = audit_chain(['a','b']); b = audit_chain(['c','b'])
        self.assertEqual(a[1]['previous'], a[0]['sha256'])
        self.assertNotEqual(a[1]['sha256'], b[1]['sha256'])
