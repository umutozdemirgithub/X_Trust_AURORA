import unittest
from xtrust.domain.state import JobState, Validity, Approval, transition, approve
from xtrust.domain.artifacts import Artifact, digest, canonical_json, affected

class FoundationTests(unittest.TestCase):
    def test_lifecycle(self):
        self.assertEqual(transition(JobState.RUNNING, JobState.COMPLETED), JobState.COMPLETED)
    def test_terminal_retry_rejected(self):
        with self.assertRaises(ValueError):
            transition(JobState.FAILED, JobState.RUNNING)
    def test_skip_rejected(self):
        with self.assertRaises(ValueError):
            transition(JobState.NOT_RUN, JobState.COMPLETED)
    def test_stale_approval_rejected(self):
        with self.assertRaises(ValueError):
            approve(JobState.COMPLETED, Validity.STALE)
    def test_approval(self):
        self.assertEqual(approve(JobState.COMPLETED, Validity.VALID), Approval.APPROVED)
    def test_canonical(self):
        self.assertEqual(canonical_json({"a":1,"b":2}), canonical_json({"b":2,"a":1}))
    def test_nan_rejected(self):
        with self.assertRaises(ValueError):
            canonical_json(float("nan"))
    def test_dependency_propagation(self):
        a,b,c,d = [digest(bytes([i])) for i in range(4)]
        self.assertEqual(affected((Artifact(b,(a,)),Artifact(c,(b,)),Artifact(d,())),{a}),{a,b,c})
    def test_invalid_digest(self):
        with self.assertRaises(ValueError):
            Artifact("invalid", ())
