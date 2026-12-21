import unittest
from dataclasses import replace
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_engine import analyze
from xtrust.domain.holdout_envelope import seal_holdout
from xtrust.domain.artifacts import canonical_json,digest

class FinalEngineTests(unittest.TestCase):
    def setUp(self):
        self.d=Dataset(('x','z','y','t','private'),tuple((float(i),float(i*i%97),str(i%2),i,'private-'+str(i)) for i in range(100)),(Role.FEATURE,Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
        self.k=(Kind.FLOAT,Kind.FLOAT,Kind.CATEGORY,Kind.INTEGER,Kind.TEXT)
        self.p=generate_split(self.d,self.k,method='temporal')
    def run_method(self,method,cols,**opts):
        return analyze(self.d,self.k,self.p,method=method,columns=cols,options=opts)
    def test_train_mean_not_full_data(self):
        r=self.run_method('summary',['x'])['payload']
        self.assertEqual(r['result']['median'],29.5)
        self.assertEqual(r['train_rows'],60)
    def test_sensitive_denied(self):
        with self.assertRaises(PermissionError): self.run_method('profile',['private'])
    def test_stale_role_denied(self):
        d=replace(self.d,roles=(Role.SENSITIVE,*self.d.roles[1:]))
        with self.assertRaises(PermissionError): analyze(d,self.k,self.p,method='summary',columns=['z'])
    def test_tamper_denied(self):
        with self.assertRaises(PermissionError): analyze(self.d,self.k,replace(self.p,train=self.p.train+self.p.test),method='summary',columns=['x'])
    def test_hash(self):
        r=self.run_method('profile',['x','z'])
        self.assertEqual(r['sha256'],digest(canonical_json(r['payload'])))
    def test_unrecognized_option(self):
        with self.assertRaises(ValueError): self.run_method('summary',['x'],arbitrary=True)
    def test_unsupervised_target_denied(self):
        with self.assertRaises(PermissionError): self.run_method('pca',['x','y'])
    def test_random_reproducible(self):
        a=generate_split(self.d,self.k,seed=7); b=generate_split(self.d,self.k,seed=7)
        self.assertEqual(a,b)
        self.assertFalse(a.trusted)
    def test_stratified(self):
        p=generate_split(self.d,self.k,method='stratified')
        for part in (p.train,p.validation,p.test):
            self.assertEqual({self.d.rows[i][2] for i in part},{'0','1'})
    def test_group(self):
        d=replace(self.d,roles=(Role.FEATURE,Role.FEATURE,Role.GROUP,Role.TIME,Role.SENSITIVE))
        with self.assertRaises(ValueError): generate_split(d,self.k,method='group')
        d=Dataset(('group','x'),tuple((str(i//5),i) for i in range(50)),(Role.GROUP,Role.FEATURE))
        p=generate_split(d,(Kind.TEXT,Kind.INTEGER),method='group')
        sets=[{d.rows[i][0] for i in part} for part in (p.train,p.validation,p.test)]
        self.assertFalse(sets[0]&sets[1] or sets[0]&sets[2] or sets[1]&sets[2])
    def test_split_invalid_fractions(self):
        with self.assertRaises(ValueError): generate_split(self.d,self.k,validation=.7,test=.4)
    def test_numeric_kernels(self):
        for method,cols,opts in [
          ('profile',['x','z'],{}),('types',['y'],{}),('cardinality',['x'],{}),('constant',['x'],{}),
          ('missingness',['x'],{}),('duplicates',['x'],{}),('summary',['x'],{}),('bootstrap_mean',['x'],{'resamples':200}),
          ('shape',['x'],{}),('shapiro',['x'],{}),('zero_mass',['x'],{}),('iqr_outliers',['x'],{}),
          ('range_audit',['x'],{'lower':0,'upper':50}),('isolation_forest',['x','z'],{}),('lof',['x','z'],{'neighbors':5}),
          ('pearson',['x','z'],{}),('spearman',['x','z'],{}),('kendall',['x','z'],{}),('histogram_mi',['x','z'],{}),
          ('vif',['x','z'],{}),('pca',['x','z'],{}),('tsne',['x','z'],{}),('silhouette',['x','z'],{}),
          ('separability',['x','z','y'],{}),('seasonality',['x'],{'period':5}),('trend',['x'],{}),
          ('stationarity_screen',['x'],{}),('acf',['x'],{'lags':5}),('welch',['x'],{'fs':1,'segment':16}),
          ('temporal_gaps',['t'],{}),('train_window_drift',['x'],{}),('class_balance',['y'],{}),
          ('target_copy',['x','y'],{}),('format_audit',['y'],{}),('text_profile',['y'],{}),
          ('hypotheses',['x'],{}),('blueprint',['x'],{}),('reproducibility',['x'],{}),('report_payload',['x'],{})]:
            with self.subTest(method=method):
                r=self.run_method(method,cols,**opts)
                self.assertEqual(r['payload']['method'],method)
                self.assertEqual(r['sha256'],digest(canonical_json(r['payload'])))
    def test_vault_envelope(self):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.exceptions import InvalidTag
        from xtrust.domain.dataset_contract import bind_contract
        import json
        key=AESGCM.generate_key(bit_length=256)
        a=seal_holdout(self.d,self.k,self.p,key); b=seal_holdout(self.d,self.k,self.p,key)
        self.assertNotEqual(a.nonce,b.nonce)
        c=bind_contract(self.d,self.k)
        aad=canonical_json({'purpose':'holdout-v1','dataset':self.d.version_hash,'contract':c.contract_hash,'split':self.p.split_hash})
        raw=json.loads(AESGCM(key).decrypt(a.nonce,a.ciphertext,aad))
        self.assertEqual(raw['indices'],list(self.p.test))
        self.assertEqual(raw['rows'],[list(self.d.rows[i]) for i in self.p.test])
        with self.assertRaises(InvalidTag): AESGCM(key).decrypt(a.nonce,a.ciphertext[:-1]+bytes([a.ciphertext[-1]^1]),aad)
        with self.assertRaises(InvalidTag): AESGCM(key).decrypt(a.nonce,a.ciphertext,aad+b'!')
    def test_vault_tamper_split(self):
        with self.assertRaises(PermissionError): seal_holdout(self.d,self.k,replace(self.p,test=self.p.train),bytes(32))

class FinalIntegrationTests(unittest.TestCase):
    def test_verified_gates_and_fail_closed_production(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from xtrust.infrastructure.store import Store
        from xtrust.domain.provenance import Snapshot
        from xtrust.domain.gates import Gate
        from xtrust.application.scientific_service import _BranchAnalysisCore, ScientificService
        with TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'test.db')
            raw=canonical_json({'columns':['x','y'],'rows':[[i,i*2] for i in range(12)]})
            root=store.put(raw); snap=Snapshot(raw); ids=snap.row_ids
            contract=canonical_json({'dataset':snap.identity,'columns':['x','y'],'features':['x'],'targets':['y'],'problem':'regression'})
            plan=canonical_json({'dataset':snap.identity,'contract':digest(contract),'rows':ids,'train':ids[:6],
                                 'validation':ids[6:9],'calibration':[],'test':ids[9:],'method':'random'})
            svc=_BranchAnalysisCore(store,root)
            first=svc.advance(svc.start(),Gate.DATA_CONTRACT,store.put(contract))
            with self.assertRaises(PermissionError): svc.parameterized_analysis(first,(Kind.INTEGER,Kind.INTEGER),method='summary',columns=['x'])
            second=svc.advance(first,Gate.SPLIT_PLAN,store.put(plan))
            result=svc.parameterized_analysis(second,(Kind.INTEGER,Kind.INTEGER),method='summary',columns=['x'])
            self.assertEqual(result['payload']['result']['median'],2.5)
            self.assertIn('verified_g02',result['payload'])
            with self.assertRaises(PermissionError): ScientificService(store,root).parameterized_analysis(second,(Kind.INTEGER,Kind.INTEGER),method='summary',columns=['x'])
    def test_hub(self):
        from xtrust.domain.hub_operations import data_card,compare_versions,privacy_assessment,redact_columns,check_constraints
        d=Dataset(('x','email'),((1,'a@example.invalid'),(2,None)),(Role.FEATURE,Role.SENSITIVE))
        self.assertEqual(privacy_assessment(d)['suspected_email_counts'],{'email':1})
        masked=redact_columns(d,['email'])
        self.assertIsNone(masked.rows[0][1])
        self.assertEqual(masked.roles[1],Role.IGNORE)
        self.assertEqual(compare_versions(d,masked)['added_rows'],1)
        self.assertFalse(data_card(d,(Kind.INTEGER,Kind.TEXT),{})['authorization'])
        self.assertTrue(check_constraints(d,{'x':{'type':'integer'},'email':{'type':'string','nullable':True}})['valid'])
    def test_duplicate_boundary(self):
        d=Dataset(('x',),((1,),(2,),(3,),(1,),(4,),(5,)),(Role.FEATURE,))
        from xtrust.domain.dataset_contract import bind_contract,plan_split
        k=(Kind.INTEGER,); p=plan_split(d,bind_contract(d,k),(0,1,2),(3,),(4,5),method='random')
        with self.assertRaises(PermissionError): analyze(d,k,p,method='profile',columns=['x'])
    def test_hub_facade_deny_before_io(self):
        from xtrust.application.data_hub import DataHub
        class NoRead:
            def read(self,*args): raise AssertionError('Unqualified storage access')
        hub=DataHub(NoRead())
        for call in (lambda:hub.plan('x',()),lambda:hub.card('x',(),{}),lambda:hub.compare('a','b'),
                     lambda:hub.mask('x',['a']),lambda:hub.constraints('x',{})):
            with self.assertRaises(PermissionError): call()
    def test_numeric_feature_target(self):
        d=Dataset(('x','y'),tuple((i,3*i+5) for i in range(30)),(Role.FEATURE,Role.TARGET))
        k=(Kind.INTEGER,Kind.INTEGER); p=generate_split(d,k)
        r=analyze(d,k,p,method='feature_target',columns=['x','y'])
        self.assertAlmostEqual(r['payload']['result'][0],1.0)
