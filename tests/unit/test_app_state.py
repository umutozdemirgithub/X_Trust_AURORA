import unittest
from xtrust.application.app_state import ApplicationState
from xtrust.ui.bridge import ApplicationBridge
from xtrust.ui.job_bridge import JobBridge

class ApplicationStateTests(unittest.TestCase):
    def test_defaults_and_copy(self):
        state = ApplicationState()
        snap = state.snapshot()
        self.assertEqual(snap["mode"], "Smart Guided")
        snap["mode"] = "Expert"
        self.assertEqual(state.snapshot()["mode"], "Smart Guided")

    def test_navigation_binding(self):
        state = ApplicationState()
        bridge = ApplicationBridge(state=state)
        bridge.navigate("Data Hub")
        bridge.selectMode("Expert")
        self.assertEqual(state.snapshot()["module"], "Data Hub")
        self.assertEqual(state.snapshot()["mode"], "Expert")
        self.assertEqual([e.topic for e in state.events_since()], ["module", "mode"])

    def test_duplicate_and_invalid(self):
        state = ApplicationState()
        self.assertFalse(state.update("module", "Overview"))
        with self.assertRaises(ValueError):
            state.update("gate", "PASS")
        self.assertEqual(state.events_since(), ())

    def test_job_projection(self):
        state = ApplicationState()
        bridge = JobBridge(state=state)
        try:
            bridge._publish()
            self.assertEqual(state.snapshot()["job"], "NOT RUN")
            self.assertEqual(state.events_since(), ())
        finally:
            bridge.close()
