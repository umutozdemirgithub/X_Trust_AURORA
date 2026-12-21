import unittest
from threading import Event
from xtrust.application.jobs import JobManager
from xtrust.domain.state import JobState

class JobTests(unittest.TestCase):
    def setUp(self):
        self.manager = JobManager(workers=1, capacity=2)
        self.addCleanup(self.manager.close)

    def test_completion(self):
        key = self.manager.submit(lambda token, progress: progress(50))
        snap = self.manager.wait(key, 5)
        self.assertEqual(snap.state, JobState.COMPLETED)
        self.assertEqual(snap.progress, 100)

    def test_failure(self):
        def fail(token, progress):
            raise ValueError("private")
        snap = self.manager.wait(self.manager.submit(fail), 5)
        self.assertEqual(snap.state, JobState.FAILED)
        self.assertEqual(snap.error, "ValueError")

    def test_running_cancel(self):
        started = Event()
        def task(token, progress):
            started.set()
            token.wait(5)
        key = self.manager.submit(task)
        self.assertTrue(started.wait(5))
        self.assertTrue(self.manager.cancel(key))
        self.assertEqual(self.manager.wait(key, 5).state, JobState.CANCELLED)

    def test_queue_capacity_and_cancel(self):
        started = Event()
        def task(token, progress):
            started.set()
            token.wait(5)
        first = self.manager.submit(task)
        self.assertTrue(started.wait(5))
        second = self.manager.submit(task)
        self.assertEqual(self.manager.snapshot(second).state, JobState.QUEUED)
        with self.assertRaises(RuntimeError):
            self.manager.submit(task)
        self.assertTrue(self.manager.cancel(second))
        self.assertEqual(self.manager.wait(second, 5).state, JobState.CANCELLED)
        self.manager.cancel(first)

    def test_unique_runs(self):
        task = lambda token, progress: None
        first = self.manager.submit(task)
        self.manager.wait(first, 5)
        second = self.manager.submit(task)
        self.assertNotEqual(first, second)
        self.manager.wait(second, 5)

    def test_invalid_progress(self):
        key = self.manager.submit(lambda token, progress: progress(-1))
        self.assertEqual(self.manager.wait(key, 5).state, JobState.FAILED)

    def test_closed(self):
        self.manager.close()
        with self.assertRaises(RuntimeError):
            self.manager.submit(lambda token, progress: None)
