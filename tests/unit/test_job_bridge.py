import unittest
from threading import Event
from xtrust.ui.job_bridge import diagnostic_task, JobBridge

class JobBridgeTests(unittest.TestCase):
    def test_diagnostic_cancelled(self):
        token = Event()
        token.set()
        values = []
        diagnostic_task(token, values.append)
        self.assertEqual(values, [])

    def test_initial_properties(self):
        bridge = JobBridge()
        try:
            self.assertEqual(bridge.status, "NOT RUN")
            self.assertEqual(bridge.progress, 0)
            self.assertFalse(bridge.busy)
            self.assertFalse(bridge.cancel())
        finally:
            bridge.close()
