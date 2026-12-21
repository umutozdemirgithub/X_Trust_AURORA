import unittest
from xtrust.application.execution_audit import ExecutionAudit
from xtrust.application.jobs import JobManager

class AuditTests(unittest.TestCase):
    def test_bounded_sequence(self):
        audit = ExecutionAudit(2)
        for i in range(3):
            audit.record(str(i), 'QUEUED')
        self.assertEqual([e.sequence for e in audit.snapshot()], [2, 3])
    def test_invalid_capacity(self):
        for value in (0, True, -1, 65537):
            with self.assertRaises(ValueError):
                ExecutionAudit(value)
    def test_lifecycle_and_recovery(self):
        manager = JobManager(workers=1)
        try:
            def fail(token, progress):
                raise RuntimeError('private detail')
            first = manager.submit(fail)
            manager.wait(first, 5)
            second = manager.submit(lambda token, progress: None)
            manager.wait(second, 5)
            events = manager.audit_snapshot()
            self.assertEqual([e.state for e in events if e.run_id == first], ['QUEUED','RUNNING','FAILED'])
            self.assertEqual([e.state for e in events if e.run_id == second], ['QUEUED','RUNNING','COMPLETED'])
            self.assertNotIn('private detail', repr(events))
        finally:
            manager.close()

class AuditExportTests(unittest.TestCase):
    def test_roundtrip_and_truncation(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from xtrust.application.execution_audit import verify_snapshot
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'audit.json'
            audit = ExecutionAudit(2)
            for i in range(3):
                audit.record(str(i), 'QUEUED')
            digest = audit.export_snapshot(path)
            payload = verify_snapshot(path, digest)
            self.assertEqual(payload['last_sequence'], 3)
            self.assertEqual([e['sequence'] for e in payload['events']], [2, 3])

    def test_tamper(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from xtrust.application.execution_audit import verify_snapshot
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'audit.json'
            audit = ExecutionAudit()
            audit.record('run', 'QUEUED')
            digest = audit.export_snapshot(path)
            path.write_text(path.read_text().replace('QUEUED', 'COMPLETED'))
            with self.assertRaises(ValueError):
                verify_snapshot(path, digest)

    def test_replace_failure_preserves_previous(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'audit.json'
            audit = ExecutionAudit()
            audit.export_snapshot(path)
            previous = path.read_bytes()
            audit.record('run', 'QUEUED')
            with patch('os.replace', side_effect=OSError('blocked')):
                with self.assertRaises(OSError):
                    audit.export_snapshot(path)
            self.assertEqual(path.read_bytes(), previous)
            self.assertEqual(list(Path(folder).iterdir()), [path])
