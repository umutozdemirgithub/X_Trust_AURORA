import json, tempfile, unittest, hashlib
from pathlib import Path
from xtrust.infrastructure.guest_observation import inspect_guest

class GuestObservationTests(unittest.TestCase):
    def test_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'output').mkdir(); p=root/'output'/'guest-observation.json'
            digest='a'*64
            data=dict(schema=1,purpose='SYNTHETIC_ONLY',input_sha256=digest,approved_input_read=True,input_write_denied=True,guest_identity='guest',scientific_access='BLOCKED')
            p.write_text(json.dumps(data),encoding='utf-8-sig')
            result=inspect_guest(root,digest)
            self.assertEqual(result['observation_sha256'], hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertEqual(result['status'],'REVIEW_REQUIRED'); self.assertFalse(result['native_isolation_verified']); self.assertEqual(result['scientific_access'],'BLOCKED')
            data['input_write_denied']=False; p.write_text(json.dumps(data)); self.assertEqual(inspect_guest(root,digest)['status'],'BLOCKED')
            data['scientific_access']='READY'; p.write_text(json.dumps(data)); self.assertRaises(ValueError,inspect_guest,root,digest)
    def test_extra_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'output').mkdir(); (root/'output'/'extra').touch()
            self.assertRaises(ValueError,inspect_guest,root,'a'*64)
