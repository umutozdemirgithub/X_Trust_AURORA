import unittest
from xtrust.domain.closure_contracts import validate_rows

class ContractTests(unittest.TestCase):
    def test_types(self):
        self.assertTrue(validate_rows([{'x':1,'y':True,'z':'a'}],{'x':{'type':'integer'},'y':{'type':'boolean'},'z':{'type':'string'}})['valid'])
    def test_bool_not_int(self):
        self.assertFalse(validate_rows([{'x':True}],{'x':{'type':'integer'}})['valid'])
    def test_constraints(self):
        r=validate_rows([{'x':1},{'x':1},{'x':-1}],{'x':{'type':'integer','min':0,'unique':True}})
        self.assertEqual(r['errors'],[(1,'x','duplicate'),(2,'x','min')])
    def test_null(self):
        self.assertTrue(validate_rows([{'x':None}],{'x':{'type':'float','nullable':True}})['valid'])
    def test_nonfinite(self):
        self.assertFalse(validate_rows([{'x':float('nan')}],{'x':{'type':'float'}})['valid'])
    def test_invalid_spec(self):
        with self.assertRaises(ValueError): validate_rows([],{'x':{'type':'integer','unknown':True}})
