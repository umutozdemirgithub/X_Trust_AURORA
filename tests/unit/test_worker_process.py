import unittest
import threading
from xtrust.application.worker import diagnostic_task

class WorkerProcessTests(unittest.TestCase):
    def test_complete(self):
        values = []
        diagnostic_task(threading.Event(), values.append)
        self.assertEqual(values, list(range(1, 101)))

    def test_cancel(self):
        token = threading.Event()
        values = []
        def report(value):
            values.append(value)
            token.set()
        diagnostic_task(token, report)
        self.assertEqual(values, [1])
