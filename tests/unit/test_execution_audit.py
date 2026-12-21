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
