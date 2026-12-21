import json
import unittest
from xtrust.application.isolation_qualification import Probe
from xtrust.infrastructure.isolation_evidence import decode_evidence


class EvidenceTests(unittest.TestCase):
    def report(self, **changes):
        report = dict(schema=1, purpose='SYNTHETIC_ONLY', input_sha256='a'*64,
                      observations={p.value: True for p in Probe})
        report.update(changes)
        return json.dumps(report).encode()

    def test_complete_never_authorizes(self):
        result = decode_evidence(self.report(), 'a'*64)
        self.assertEqual(result.qualification.status, 'REVIEW_REQUIRED')
        self.assertEqual(result.qualification.scientific_access, 'BLOCKED')

    def test_missing(self):
        self.assertEqual(decode_evidence(self.report(observations={}), 'a'*64).qualification.status, 'BLOCKED')

    def test_wrong_binding(self):
        with self.assertRaises(ValueError):
            decode_evidence(self.report(), 'b'*64)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            decode_evidence(b'{"schema":1,"schema":1}', 'a'*64)

    def test_invalid(self):
        for payload in (b'x'*8193, b'\xff', self.report(schema=True), self.report(purpose='PRODUCTION')):
            with self.subTest(payload=payload[:20]), self.assertRaises(ValueError):
                decode_evidence(payload, 'a'*64)
