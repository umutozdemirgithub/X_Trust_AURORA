import unittest
from xtrust.ui.bridge import ApplicationBridge

class QtBridgeTests(unittest.TestCase):
    def setUp(self):
        self.bridge = ApplicationBridge()

    def test_module_signal(self):
        seen = []
        self.bridge.moduleChanged.connect(lambda: seen.append(self.bridge.activeModule))
        self.assertTrue(self.bridge.navigate("Data Hub"))
        self.assertEqual(seen, ["Data Hub"])

    def test_mode_signal(self):
        seen = []
        self.bridge.modeChanged.connect(lambda: seen.append(self.bridge.modeIndex))
        self.assertTrue(self.bridge.selectMode("Expert"))
        self.assertEqual(seen, [2])

    def test_rejection(self):
        seen = []
        self.bridge.rejected.connect(seen.append)
        self.assertFalse(self.bridge.navigate("invalid"))
        self.assertFalse(self.bridge.selectMode("invalid"))
        self.assertEqual(len(seen), 2)
        self.assertEqual(self.bridge.activeModule, "Overview")
        self.assertEqual(self.bridge.mode, "Smart Guided")

    def test_no_duplicate_signal(self):
        seen = []
        self.bridge.moduleChanged.connect(lambda: seen.append(1))
        self.bridge.navigate("Overview")
        self.assertEqual(seen, [])

    def test_properties(self):
        self.assertEqual(len(self.bridge.groups), 6)
        self.assertEqual(sum(len(g["modules"]) for g in self.bridge.groups), 16)
        self.assertEqual(self.bridge.modes, ["Automatic", "Smart Guided", "Expert"])
