import unittest
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind, convert_schema

class SchemaTests(unittest.TestCase):
    def test_types(self):
        d=Dataset(('id','n','x','b'),(('001','12','-1.2e2','TRUE'),), (Role.ID,Role.FEATURE,Role.FEATURE,Role.FEATURE))
        r=convert_schema(d,(Kind.TEXT,Kind.INTEGER,Kind.FLOAT,Kind.BOOLEAN))
        self.assertEqual(r.rows,(('001',12,-120.,True),))
        self.assertNotEqual(r.data_hash,d.data_hash)
        self.assertEqual(d.rows[0][1],'12')
    def test_missing(self):
        d=Dataset(('x',),((None,),),(Role.FEATURE,))
        self.assertEqual(convert_schema(d,(Kind.FLOAT,)),d)
    def test_invalid(self):
        for v in ('NaN','inf','1e999','1,2',' 1','1_2'):
            with self.subTest(v=v),self.assertRaises(ValueError):
                convert_schema(Dataset(('x',),((v,),),(Role.FEATURE,)),(Kind.FLOAT,))
    def test_id(self):
        with self.assertRaises(ValueError): convert_schema(Dataset(('id',),(('001',),),(Role.ID,)),(Kind.INTEGER,))
    def test_shape(self):
        with self.assertRaises(ValueError): convert_schema(Dataset(('x',),(),(Role.FEATURE,)),('float',))
    def test_no_partial(self):
        d=Dataset(('x',),(('1',),('bad',)),(Role.FEATURE,))
        with self.assertRaises(ValueError): convert_schema(d,(Kind.INTEGER,))
        self.assertEqual(d.rows,(('1',),('bad',)))
