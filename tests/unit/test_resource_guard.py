import os
import unittest
from xtrust.application.resource_guard import ResourceBudget, ProcessResourceGuard

class ResourceGuardTests(unittest.TestCase):
    def test_boundary(self):
        ResourceBudget(100, 2).check(100, 2)
    def test_rss(self):
        with self.assertRaises(RuntimeError):
            ResourceBudget(100, 2).check(101, 1)
    def test_cpu(self):
        with self.assertRaises(RuntimeError):
            ResourceBudget(100, 2).check(99, 2.1)
    def test_invalid_budget(self):
        for args in [(True, 1), (0, 1), (1, float('nan')), (1, -1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                ResourceBudget(*args)
    def test_invalid_sample(self):
        with self.assertRaises(ValueError):
            ResourceBudget().check(1, float('inf'))
    def test_real_process(self):
        self.assertTrue(ProcessResourceGuard(os.getpid(), ResourceBudget(2**40, 10**6)).check())
