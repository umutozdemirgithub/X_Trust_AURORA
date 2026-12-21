import unittest
from xtrust.application.isolation_qualification import assess, Probe
from xtrust.application.execution_policy import ExecutionPolicy, Operation


class IsolationQualificationTests(unittest.TestCase):
    def test_empty(self):
        result = assess({})
        self.assertEqual(len(result.missing), 8)
        self.assertEqual(result.status, 'BLOCKED')

    def test_failure(self):
        result = assess({p.value: p is not Probe.NETWORK_DENIED for p in Probe})
        self.assertEqual(result.failed, ('network_denied',))
        self.assertEqual(result.status, 'BLOCKED')

    def test_complete_untrusted(self):
        result = assess({p.value: True for p in Probe})
        self.assertEqual(result.status, 'REVIEW_REQUIRED')
        self.assertEqual(result.scientific_access, 'BLOCKED')
        with self.assertRaises(PermissionError):
            ExecutionPolicy().authorize(Operation.SCIENTIFIC)

    def test_invalid(self):
        for value in ({'network_denied': 1}, {'unknown': True}, []):
            with self.subTest(value=value), self.assertRaises(ValueError):
                assess(value)
