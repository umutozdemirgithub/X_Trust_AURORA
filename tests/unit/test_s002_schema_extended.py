import unittest
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind, convert_schema, suggest_schema

class ExtendedSchemaTests(unittest.TestCase):
    def dataset(self, *values, role=Role.FEATURE):
        return Dataset(('x',), tuple((v,) for v in values), (role,))
    def test_date(self):
        self.assertEqual(convert_schema(self.dataset('2024-02-29'), (Kind.DATETIME,)).rows, (('2024-02-29',),))
    def test_offset(self):
        self.assertEqual(convert_schema(self.dataset('2024-01-01T12:30:00Z'), (Kind.DATETIME,)).rows, (('2024-01-01T12:30:00+00:00',),))
    def test_bad_dates(self):
        for v in ('2023-02-29','01/02/2024','2024-01-01T25:00:00'):
            with self.subTest(v=v), self.assertRaises(ValueError):
                convert_schema(self.dataset(v), (Kind.DATETIME,))
    def test_category(self):
        d=self.dataset('a','b',None)
        self.assertEqual(convert_schema(d,(Kind.CATEGORY,)),d)
    def test_suggestions(self):
        for values,kind in [(('1','2'),Kind.INTEGER),(('1.5','2'),Kind.FLOAT),(('TRUE','false'),Kind.BOOLEAN),(('2024-01-01',),Kind.DATETIME),(('001','2'),Kind.TEXT),(('1','x'),Kind.TEXT),((None,),Kind.TEXT)]:
            with self.subTest(values=values): self.assertEqual(suggest_schema(self.dataset(*values)),(kind,))
    def test_id(self):
        self.assertEqual(suggest_schema(self.dataset('123',role=Role.ID)),(Kind.TEXT,))
    def test_immutable(self):
        d=self.dataset('1','2'); h=d.version_hash
        suggest_schema(d)
        self.assertEqual(d.version_hash,h)
