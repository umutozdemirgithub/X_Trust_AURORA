import unittest
from xtrust.domain.closure_inventory import coverage_inventory, DEMOS
from xtrust.domain.consolidated_science import synthetic_preview

class ClosureInventoryTests(unittest.TestCase):
    def test_inventory(self):
        rows=coverage_inventory()
        self.assertEqual(len(rows),72)
        self.assertEqual(len({(r['module'],r['tab']) for r in rows}),72)
        self.assertEqual(sum(r['workspace']=='Data Hub' for r in rows),32)
    def test_fail_closed(self):
        self.assertTrue(all(r['production_access']=='BLOCKED' for r in coverage_inventory()))
        self.assertEqual(sum(r['status']=='SYNTHETIC_PARTIAL' for r in coverage_inventory()),len(DEMOS))
    def test_mapped_methods(self):
        for methods in DEMOS.values():
            for method in methods:
                self.assertEqual(synthetic_preview(method)['method'],method)
