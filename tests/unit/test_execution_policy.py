import unittest
from xtrust.application.execution_policy import ExecutionPolicy, Operation

class ExecutionPolicyTests(unittest.TestCase):
    def test_diagnostic_allowed(self):
        ExecutionPolicy().authorize(Operation.DIAGNOSTIC)
    def test_science_blocked(self):
        with self.assertRaises(PermissionError):
            ExecutionPolicy().authorize(Operation.SCIENTIFIC)
    def test_untyped_operation_blocked(self):
        with self.assertRaises(PermissionError):
            ExecutionPolicy().authorize('diagnostic')
