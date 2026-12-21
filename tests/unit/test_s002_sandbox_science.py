import json,unittest
from copy import deepcopy
from xtrust.application.sandbox_science import acceptance_packet,parse_packet,run_acceptance,validate_response,stage_scientific_request,request_packet
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.infrastructure.sandbox_v4 import review
from xtrust.application.sandbox_worker_probe import probe_capsule

class SandboxScienceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet=acceptance_packet('b'*32)
        cls.receipt=run_acceptance(cls.packet)
        cls.control={'nonce':'b'*32,'input_sha256':digest(cls.packet),'exe_sha256':'a'*64}
        cls.guest={'schema':4,'purpose':'SYNTHETIC_ONLY','nonce':'b'*32,'input_sha256':digest(cls.packet),
          'input_write_denied':True,'unmapped_canary_read_denied':True,'unmapped_canary_write_denied':True,
          'child_canary_read_denied':True,'default_route_count':0,'guest_admin':False,
          'guest_identity':'guest','guest_sid':'S-1-5-21-1-2-3-1000','runtime_write_denied':True,
          'exe_sha256':'a'*64,'scientific_access':'BLOCKED'}
    def test_actual_cv(self):
        r=validate_response(self.packet,self.receipt)
        self.assertEqual(r['result']['payload']['scope'],'INNER_CV_INTERNAL_ONLY')
        x=r['result']['payload']['scores']
        self.assertLess(x[1]['summary']['rmse']['mean'],x[0]['summary']['rmse']['mean'])
        self.assertFalse(r['native_isolation_verified'])
    def test_malformed_request(self):
        for packet in (b'{}',self.packet+b' ',self.packet.replace(b'"schema":1',b'"schema":1,"schema":1')):
            with self.assertRaises(ValueError):parse_packet(packet)
    def test_frozen_entry_rejects_other_valid_request(self):
        raw,sha=probe_capsule()
        p=request_packet(raw,sha,'summary',['x'],{},'b'*32)
        with self.assertRaises(PermissionError):run_acceptance(p)
    def test_public_stage_denies(self):
        with self.assertRaises(PermissionError):stage_scientific_request('untrusted-path')
    def test_request_binding(self):
        with self.assertRaises(ValueError):validate_response(acceptance_packet('c'*32),self.receipt)
    def test_replay_review(self):
        result=review(self.packet,canonical_json(self.guest),self.receipt,self.control,'S-1-5-21-4-5-6-1000')
        self.assertEqual(result['cv_numerical_replay'],'PASS')
        self.assertFalse(result['native_isolation_verified'])
        self.assertEqual(result['scientific_access'],'BLOCKED')
    def test_failed_observation(self):
        guest=deepcopy(self.guest);guest['default_route_count']=1
        r=review(self.packet,canonical_json(guest),self.receipt,self.control,'S-1-5-21-4-5-6-1000')
        self.assertEqual(r['status'],'BLOCKED')
    def test_rehashed_scores_rejected_by_replay(self):
        r=json.loads(self.receipt);p=r['result']['payload']
        from xtrust.domain.capsule_cv import summarize
        p['scores'][0]['fold_scores'][0]['mae']+=1
        p['scores'][0]['summary']=summarize(p['scores'][0]['fold_scores'],['mae','rmse'])
        r['result']['sha256']=digest(canonical_json(p))
        with self.assertRaises(ValueError):review(self.packet,canonical_json(self.guest),canonical_json(r),self.control,'S-1-5-21-4-5-6-1000')
