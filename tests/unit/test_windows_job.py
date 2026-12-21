import os
import multiprocessing as mp
import unittest
from xtrust.infrastructure.windows_job import WindowsJob


def wait_for_release(event):
    event.wait(30)


class WindowsJobTests(unittest.TestCase):
    @unittest.skipUnless(os.name == 'nt', 'Requires native Windows')
    def test_close_terminates_assigned_process(self):
        ctx = mp.get_context('spawn')
        event = ctx.Event()
        process = ctx.Process(target=wait_for_release, args=(event,))
        process.start()
        try:
            job = WindowsJob(process.pid)
            job.close()
            process.join(5)
            self.assertFalse(process.is_alive())
            self.assertNotEqual(process.exitcode, 0)
        finally:
            if process.is_alive():
                process.kill()
                process.join(5)
            process.close()

    @unittest.skipIf(os.name == 'nt', 'Non-Windows guard')
    def test_unsupported_platform_fails_closed(self):
        with self.assertRaises(OSError):
            WindowsJob(os.getpid())
