import json
import unittest
from xtrust.domain.gates import Gate
from xtrust.domain.protocol import REFERENCES, validate_contract

class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.refs = {format(i, '064x'): b'evidence' for i in range(1, 10)}
        self.parent = next(iter(self.refs))
    def payload(self, gate):
        return dict(zip(REFERENCES[gate], self.refs))
    def check(self, gate, obj):
        return validate_contract(gate, json.dumps(obj).encode(), self.parent, self.refs.__getitem__)
    def test_all_five_contracts(self):
        for gate in REFERENCES:
            with self.subTest(gate=gate):
                self.assertTrue(self.check(gate, self.payload(gate)))
    def test_missing_field(self):
        for gate in REFERENCES:
            obj = self.payload(gate); obj.pop(REFERENCES[gate][-1])
            self.assertFalse(self.check(gate, obj))
    def test_wrong_predecessor(self):
        obj = self.payload(Gate.CHAMPION); obj['protocol'] = format(2, '064x')
        self.assertFalse(self.check(Gate.CHAMPION, obj))
    def test_missing_artifact(self):
        obj = self.payload(Gate.ARCHIVE); obj['report'] = 'f'*64
        self.assertFalse(self.check(Gate.ARCHIVE, obj))
    def test_extra_approval(self):
        obj = self.payload(Gate.PROTOCOL); obj['passed'] = True
        self.assertFalse(self.check(Gate.PROTOCOL, obj))
    def test_duplicate_key(self):
        raw = json.dumps(self.payload(Gate.PROTOCOL))[:-1] + ', "split": "' + self.parent + '"}'
        self.assertFalse(validate_contract(Gate.PROTOCOL, raw.encode(), self.parent, self.refs.__getitem__))
    def test_invalid_gate(self):
        self.assertFalse(self.check(Gate.DATA_CONTRACT, {}))
