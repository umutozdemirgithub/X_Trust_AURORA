import unittest
from copy import deepcopy
from xtrust.application.sandbox_worker_probe import probe_capsule
from xtrust.application.projected_worker import validate_result
from xtrust.domain.train_capsule import analyze_capsule
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.infrastructure.sandbox_v3 import review

class WorkerBindingTests(unittest.TestCase):
    def setUp(self):
        self.raw,self.sha=probe_capsule()
        self.result=analyze_capsule(self.raw,self.sha,method='summary',columns=['x'])
    def verify(self,r):
        validate_result(r,self.raw,self.sha,'summary',['x'],None)
    def test_valid(self): self.verify(self.result)
    def test_rehashed_wrong_request(self):
        for key,value in [('method','kde'),('columns',['y']),('options',{'bins':2}),('train_rows',61),('dataset_hash','0'*64),('scope','other'),('complete_cases',61)]:
            with self.subTest(key=key):
                r=deepcopy(self.result);r['payload'][key]=value;r['sha256']=digest(canonical_json(r['payload']))
                with self.assertRaises(ValueError):self.verify(r)
    def test_wrong_validation_counts(self):
        with self.assertRaises(ValueError):validate_result({'capsule_sha256':self.sha},self.raw,self.sha,'__validate__',[],None)
    def test_synthetic_receipt_rehashed_wrong_statistic(self):
        r=deepcopy(self.result);r['payload']['complete_cases']=59;r['sha256']=digest(canonical_json(r['payload']))
        c={'nonce':'b'*32,'input_sha256':'a'*64}
        receipt={'schema':3,'purpose':'SYNTHETIC_ONLY',**c,'result':r,'profile':{'windows_job_assigned':True,'peak_sampled_rss_bytes':10},'scientific_access':'BLOCKED','native_isolation_verified':False}
        with self.assertRaises(ValueError):review(canonical_json(receipt),c)
