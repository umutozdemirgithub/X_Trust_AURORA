import unittest
from xtrust.application.app_state import ApplicationState
from xtrust.application.events import EventBus

class StateMonitorTests(unittest.TestCase):
    def test_job_projection(self):
        state = ApplicationState()
        state.update_job("RUNNING", "abc", "20")
        values, events = state.monitor()
        self.assertEqual((values["job"], values["run_id"], values["progress"]), ("RUNNING", "abc", "20"))
        self.assertEqual([e.topic for e in events], ["job", "run_id", "progress"])

    def test_invalid_batch(self):
        state = ApplicationState()
        with self.assertRaises(ValueError):
            state.update_job("RUNNING", "abc", 20)
        self.assertEqual(state.snapshot()["job"], "NOT RUN")

    def test_recent_after_overflow(self):
        bus = EventBus(2)
        for i in range(4):
            bus.publish("job", str(i))
        self.assertEqual([e.sequence for e in bus.recent()], [3, 4])
