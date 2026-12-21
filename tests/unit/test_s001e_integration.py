import io
import threading
import unittest
import zipfile
from unittest.mock import patch
from xtrust.application.execution_policy import Operation, ExecutionPolicy
from xtrust.application.jobs import JobManager
from xtrust.application.worker import diagnostic_task
from xtrust.domain.state import JobState
from xtrust.infrastructure.archive_guard import inspect_zip

def invalid_frame(sender, release):
    if release.wait(10):
        sender.send_bytes(b'wrong')
    sender.close()

def heartbeat_stall(sender, release):
    import time
    if release.wait(10):
        time.sleep(10)
    sender.close()

class IntegratedExecutionTests(unittest.TestCase):
    def test_typed_operation_denies_science_and_untyped(self):
        with self.subTest("dispatch"):
            manager = JobManager()
            self.addCleanup(manager.close)
            for op in (Operation.SCIENTIFIC, "diagnostic", lambda: None):
                with self.assertRaises(PermissionError):
                    manager.submit_operation(op)
            self.assertEqual(manager.audit_snapshot(), ())

    def test_cancel_does_not_hide_failure(self):
        manager = JobManager()
        self.addCleanup(manager.close)
        started = threading.Event()
        def task(token, progress):
            started.set()
            token.wait(5)
            raise OSError("private")
        key = manager.submit(task)
        self.assertTrue(started.wait(5))
        manager.cancel(key)
        self.assertEqual(manager.wait(key, 5).state, JobState.FAILED)

    def test_non_pickle_oversize_frame_rejected(self):
        with patch('xtrust.application.worker._diagnostic', invalid_frame):
            with self.assertRaises(OSError):
                diagnostic_task(threading.Event(), lambda _: None)

    def test_heartbeat_stall_rejected(self):
        with patch('xtrust.application.worker._diagnostic', heartbeat_stall), patch(
            'xtrust.application.worker.ExecutionPolicy', return_value=ExecutionPolicy(5, .5)):
            with self.assertRaises(TimeoutError):
                diagnostic_task(threading.Event(), lambda _: None)

    def test_archive_payload_crc_and_compressed_cap(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as z:
            z.writestr('a.txt', b'UNIQUE_PAYLOAD')
        raw = buf.getvalue()
        self.assertEqual(inspect_zip(io.BytesIO(raw), verify_payload=True), (1, 14))
        corrupt = raw.replace(b'UNIQUE_PAYLOAD', b'BROKEN_PAYLOAD')
        with self.assertRaises(zipfile.BadZipFile):
            inspect_zip(io.BytesIO(corrupt), verify_payload=True)
        with self.assertRaises(ValueError):
            inspect_zip(io.BytesIO(raw), max_archive_bytes=10)

    def test_archive_method_and_limit_type(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_BZIP2) as z:
            z.writestr('a.txt', b'payload')
        with self.assertRaises(ValueError):
            inspect_zip(buf)
        with self.assertRaises(ValueError):
            inspect_zip(buf, max_entries=True)

    def test_native_application_diagnostic_probe(self):
        import json
        import os
        from pathlib import Path
        import subprocess
        import sys
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            receipt = Path(folder) / "diagnostic.json"
            env = dict(os.environ, XTRUST_DIAGNOSTIC_RECEIPT=str(receipt),
                       QT_QPA_PLATFORM="offscreen")
            result = subprocess.run([sys.executable, "-m", "xtrust"], env=env,
                                    capture_output=True, timeout=65)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
            payload = json.loads(receipt.read_text())
            self.assertTrue(payload["completed"])
            self.assertTrue(payload["cancelled"])
            self.assertEqual(payload["scientific_execution"], "BLOCKED")

    def test_audit_export_from_bridge(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from xtrust.ui.job_bridge import JobBridge
        from xtrust.application.execution_audit import verify_snapshot
        bridge = JobBridge()
        try:
            self.assertFalse(bridge.exportAudit())
            # Create a completed internal diagnostic audit fixture without Qt timers.
            bridge._key = bridge._manager.submit(lambda token, progress: None)
            bridge._snapshot = bridge._manager.wait(bridge._key, 5)
            with TemporaryDirectory() as folder, patch(
                'xtrust.ui.job_bridge.QStandardPaths.writableLocation', return_value=folder):
                self.assertTrue(bridge.exportAudit())
                path = Path(bridge.auditPath)
                digest = bridge.auditMessage.rsplit(' ', 1)[-1]
                payload = verify_snapshot(path, digest)
                self.assertEqual(payload['events'][-1]['state'], 'COMPLETED')
                self.assertTrue(bridge.exportAudit())
                self.assertNotEqual(path, Path(bridge.auditPath))
        finally:
            bridge.close()
