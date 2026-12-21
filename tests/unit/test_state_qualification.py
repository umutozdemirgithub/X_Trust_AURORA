import unittest
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtCore import QCoreApplication
from xtrust.application.app_state import ApplicationState
from xtrust.ui.state_monitor import StateMonitor

class StateQualificationTests(unittest.TestCase):
    def test_atomic_projection(self):
        state = ApplicationState()
        def writer():
            for i in range(1, 501):
                state.update_job("RUNNING", str(i), str(i))
        def reader():
            for _ in range(1000):
                values, _ = state.monitor()
                if values["run_id"]:
                    self.assertEqual(values["run_id"], values["progress"])
        with ThreadPoolExecutor(3) as pool:
            futures = [pool.submit(writer), pool.submit(reader), pool.submit(reader)]
            for future in futures:
                future.result(timeout=10)

    def test_monitor_signal_and_deduplication(self):
        app = QCoreApplication.instance() or QCoreApplication([])
        state = ApplicationState()
        monitor = StateMonitor(state)
        try:
            seen = []
            monitor.changed.connect(lambda: seen.append(monitor.summary))
            state.update("mode", "Expert")
            monitor.refresh()
            monitor.refresh()
            self.assertEqual(len(seen), 1)
            self.assertIn("Expert", monitor.summary)
            self.assertIn("mode: Expert", monitor.history)
        finally:
            monitor._timer.stop()

    def test_monitor_latest_four(self):
        app = QCoreApplication.instance() or QCoreApplication([])
        state = ApplicationState()
        monitor = StateMonitor(state)
        try:
            for i in range(300):
                state.update("progress", str(i))
            monitor.refresh()
            lines = monitor.history.splitlines()
            self.assertEqual(len(lines), 4)
            self.assertTrue(lines[-1].endswith("progress: 299"))
        finally:
            monitor._timer.stop()
