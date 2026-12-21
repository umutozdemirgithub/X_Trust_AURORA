import unittest
from threading import Event
from xtrust.application.jobs import JobManager
from xtrust.domain.state import JobState

class JobHardeningTests(unittest.TestCase):
    def test_history_bound(self):
        manager = JobManager(1, 1, 2)
        self.addCleanup(manager.close)
        keys = []
        for _ in range(3):
            key = manager.submit(lambda token, progress: None)
            manager.wait(key, 5)
            keys.append(key)
        with self.assertRaises(KeyError):
            manager.snapshot(keys[0])
        self.assertEqual(manager.snapshot(keys[2]).state, JobState.COMPLETED)

    def test_invalid_history_limit(self):
        with self.assertRaises(ValueError):
            JobManager(1, 2, 1)

    def test_cancel_before_return(self):
        manager = JobManager(1, 2)
        self.addCleanup(manager.close)
        started = Event()
        def task(token, progress):
            started.set()
            token.wait(5)
            return "ignored"
        key = manager.submit(task)
        self.assertTrue(started.wait(5))
        self.assertTrue(manager.cancel(key))
        self.assertEqual(manager.wait(key, 5).state, JobState.CANCELLED)

    def test_terminal_cancel_rejected(self):
        manager = JobManager(1, 1)
        self.addCleanup(manager.close)
        key = manager.submit(lambda token, progress: None)
        manager.wait(key, 5)
        self.assertFalse(manager.cancel(key))

    def test_progress_regression(self):
        manager = JobManager(1, 1)
        self.addCleanup(manager.close)
        def task(token, progress):
            progress(60)
            progress(20)
        key = manager.submit(task)
        self.assertEqual(manager.wait(key, 5).state, JobState.FAILED)
