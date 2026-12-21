import threading
import unittest
from unittest.mock import patch
from xtrust.application.jobs import JobManager
from xtrust.application.worker import diagnostic_task
from xtrust.domain.state import JobState


def crash(sender, release):
    import os
    if release.wait(10):
        os._exit(17)


class WorkerRecoveryTests(unittest.TestCase):
    def test_crash_then_reuse_queue(self):
        manager = JobManager(workers=1, capacity=2)
        try:
            with patch('xtrust.application.worker._diagnostic', crash):
                key = manager.submit(diagnostic_task)
                self.assertEqual(manager.wait(key, timeout=15).state, JobState.FAILED)
            key = manager.submit(diagnostic_task)
            self.assertEqual(manager.wait(key, timeout=20).state, JobState.COMPLETED)
        finally:
            manager.close()

    def test_cancel_acknowledgement(self):
        import time
        manager = JobManager(workers=1, capacity=2)
        try:
            key = manager.submit(diagnostic_task)
            deadline = time.monotonic() + 10
            while manager.snapshot(key).progress == 0 and time.monotonic() < deadline:
                time.sleep(.01)
            self.assertGreater(manager.snapshot(key).progress, 0)
            start = time.monotonic()
            self.assertTrue(manager.cancel(key))
            self.assertEqual(manager.wait(key, timeout=5).state, JobState.CANCELLED)
            print(f'Cancellation terminal latency: {time.monotonic()-start:.6f}s')
        finally:
            manager.close()
