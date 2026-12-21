import tempfile
import unittest
from pathlib import Path
from xtrust.application.trusted import TrustedWorkflow
from xtrust.domain.artifacts import canonical_json, digest
from xtrust.domain.gates import Gate, Scope, Purpose
from xtrust.domain.provenance import Snapshot
from xtrust.infrastructure.store import Store

class TrustedTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.store=Store(Path(tmp.name)/'db')
        raw=canonical_json(dict(columns=['x','y'],rows=[[1,2],[2,3],[3,4]]))
        self.root=self.store.put(raw); s=Snapshot(raw)
        self.w=TrustedWorkflow(self.store,self.root)
        self.contract=canonical_json(dict(dataset=s.identity,columns=['x','y'],targets=['y'],features=['x'],problem='regression'))
        self.c=self.store.put(self.contract)
        a,b,c=s.row_ids
        self.plan=dict(dataset=s.identity,contract=digest(self.contract),rows=[a,b,c],train=[a],validation=[b],calibration=[],test=[c],method='random')
    def chain(self):
        return self.w.append(self.root,(),Gate.DATA_CONTRACT,self.c)
    def test_valid_chain(self):
        tip=self.w.append(self.root,self.chain(),Gate.SPLIT_PLAN,self.store.put(canonical_json(self.plan)))
        self.w.authorize(self.root,tip,Scope.TRAIN,Purpose.ANALYSIS)
    def test_wrong_root(self):
        with self.assertRaises(PermissionError): self.w.append(digest(b'other'),(),Gate.DATA_CONTRACT,self.c)
    def test_wrong_contract(self):
        self.plan['contract']=digest(b'other')
        with self.assertRaises(PermissionError): self.w.append(self.root,self.chain(),Gate.SPLIT_PLAN,self.store.put(canonical_json(self.plan)))
    def test_protocol_locked(self):
        tip=self.w.append(self.root,self.chain(),Gate.SPLIT_PLAN,self.store.put(canonical_json(self.plan)))
        with self.assertRaises(PermissionError): self.w.append(self.root,tip,Gate.PROTOCOL,self.c)
    def test_test_locked(self):
        with self.assertRaises(PermissionError): self.w.authorize(self.root,self.chain(),Scope.TEST,Purpose.FINAL_EVALUATION)
