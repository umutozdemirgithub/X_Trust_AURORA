import unittest
from xtrust.application.closure_matrix import inventory, review

class ClosureMatrixTests(unittest.TestCase):
    def test_inventory(self):
        rows=inventory()
        self.assertEqual(len(rows),72)
        from xtrust.domain.engine_inventory import ALL_METHODS
        from xtrust.domain.workbench_catalog import SEALED_HUB_VIEWS
        self.assertEqual(sum(len(r[3]) for r in rows),103+len(ALL_METHODS)+len(SEALED_HUB_VIEWS))
        self.assertEqual(len({r[2] for r in rows}),72)
    def test_empty(self):
        rows,status=review({})
        self.assertEqual(len(status.missing_tabs),72)
        self.assertFalse(any(r['passed'] for r in rows))
    def test_partial(self):
        _,_,tab,actions=next(r for r in inventory() if len(r[3])>1)
        rows,_=review({(tab,actions[0]):True})
        row=next(r for r in rows if r['tab']==tab)
        self.assertFalse(row['passed'])
        self.assertEqual(row['missing'],actions[1:])
    def test_all(self):
        rows,status=review({(t,a):True for _,_,t,aa in inventory() for a in aa},gate_prefix=7)
        self.assertTrue(all(r['passed'] for r in rows))
        self.assertEqual(status.scientific_access,'BLOCKED')
    def test_failed(self):
        _,_,t,aa=inventory()[0]
        rows,_=review({(t,aa[0]):False})
        self.assertEqual(rows[0]['failed'],(aa[0],))
    def test_invalid(self):
        with self.assertRaises(ValueError):review({('unknown','unknown'):True})
        _,_,t,aa=inventory()[0]
        with self.assertRaises(ValueError):review({(t,aa[0]):1})
