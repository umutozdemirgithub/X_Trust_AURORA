import unittest
from threading import Event
from unittest.mock import patch
from xtrust.application.worker import diagnostic_task

class WorkerPreCancelTests(unittest.TestCase):
    def test_pre_cancel_does_not_spawn(self):
        token = Event()
        token.set()
        with patch("xtrust.application.worker.mp.get_context") as context:
            diagnostic_task(token, lambda value: self.fail("Unexpected progress"))
            context.assert_not_called()
