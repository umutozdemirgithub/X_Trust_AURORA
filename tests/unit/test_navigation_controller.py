import unittest
from xtrust.navigation import GROUPS, MODULES, Mode
from xtrust.application.navigation import NavigationController

class NavigationControllerTests(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(GROUPS), 6)
        self.assertEqual(len(set(MODULES)), 16)

    def test_defaults(self):
        c = NavigationController()
        self.assertEqual(c.module, "Overview")
        self.assertEqual(c.mode, Mode.GUIDED)

    def test_all_modules(self):
        c = NavigationController()
        for name in MODULES:
            c.navigate(name)
            self.assertEqual(c.module, name)

    def test_invalid_module(self):
        c = NavigationController()
        with self.assertRaises(ValueError):
            c.navigate("invalid")
        self.assertEqual(c.module, "Overview")

    def test_all_modes(self):
        c = NavigationController()
        for mode in Mode:
            c.select_mode(mode.value)
            self.assertEqual(c.mode, mode)

    def test_invalid_mode(self):
        c = NavigationController()
        with self.assertRaises(ValueError):
            c.select_mode("invalid")
        self.assertEqual(c.mode, Mode.GUIDED)

    def test_no_change(self):
        c = NavigationController()
        self.assertFalse(c.navigate("Overview"))
        self.assertFalse(c.select_mode("Smart Guided"))
