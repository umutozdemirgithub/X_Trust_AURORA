import os
import multiprocessing as mp
import unittest
from xtrust.infrastructure.windows_job import WindowsJob


def wait_for_release(event, ready):
    ready.set()
    event.wait(60)


class WindowsJobTests(unittest.TestCase):
    def test_native_containment_or_unsupported_guard(self):
        if os.name != 'nt':
            with self.assertRaises(OSError):
                WindowsJob(os.getpid())
            return
        self._check_containment(explicit=True)
        self._check_containment(explicit=False)

    def _check_containment(self, explicit):
        ctx = mp.get_context('spawn')
        event = ctx.Event()
        ready = ctx.Event()
        process = ctx.Process(target=wait_for_release, args=(event, ready))
        process.start()
        try:
            self.assertTrue(ready.wait(10))
            self.assertTrue(process.is_alive())
            job = WindowsJob(process.pid)
            try:
                if explicit:
                    job.terminate()
                    process.join(5)
                    self.assertFalse(process.is_alive())
                    self.assertEqual(process.exitcode, 1)
            finally:
                job.close()
            process.join(5)
            self.assertFalse(process.is_alive())
            # Kill-on-close does not promise a particular exit code.
            self.assertFalse(event.is_set())
        finally:
            if process.is_alive():
                process.kill()
                process.join(5)
            process.close()
