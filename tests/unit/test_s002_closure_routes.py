import json
import tempfile
import unittest
from pathlib import Path
from base64 import b64decode
from xtrust.application.project_workbench import _ProjectWorkbenchCore,ProjectWorkbench
from xtrust.infrastructure.projects import Projects
from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind
from xtrust.domain.artifacts import digest,canonical_json
from xtrust.domain.train_capsule import create_capsule,decode_capsule,analyze_capsule
from xtrust.domain.split_generation import generate_split
from xtrust.domain.workbench_catalog import actions
from xtrust.domain.data_intelligence import MODULES_V22

class ClosureRouteTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.projects=Projects(Path(self.tmp.name)/'test.db')
        self.project=self.projects.create('Closure route')
        self.core=_ProjectWorkbenchCore(self.projects,self.project['project'],self.project['revision'])
        self.addCleanup(self.core.close)
        self.data=Dataset(('x','y','time','secret'),tuple((i,i*2,i,'SECRET'+str(i)) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
        self.kinds=(Kind.INTEGER,Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
        self.key=self.core._attach(self.data)
        self.binding=self.core.prepare(self.key,self.kinds,'regression','temporal')['binding']
    def run_action(self,tab,action,**a):return self.core.execute(tab,action,json.dumps(a))
    def test_all_routes_deny_first(self):
        for m in MODULES_V22:
            for tab in m.tabs:
                self.assertTrue(actions(tab))
                for route in actions(tab):
                    error = ValueError if (tab, route['action']) == ('Smart Advisor Health Checks', 'advisor_health') else PermissionError
                    with self.assertRaises(error):ProjectWorkbench().execute(None,None,None,tab,route['action'],'invalid json')
    def test_capsule_no_holdout_or_sensitive(self):
        raw,sha=self.core._capsule(self.binding)
        d,k,m=decode_capsule(raw,sha)
        self.assertEqual(d.columns,('x','y','time'))
        self.assertEqual([r[0] for r in d.rows],list(range(72)))
        self.assertNotIn(b'SECRET',raw)
        self.assertNotIn(b'validation',raw)
        self.assertEqual(analyze_capsule(raw,sha,method='summary',columns=['x'])['payload']['result']['median'],35.5)
    def test_capsule_integrity_and_role(self):
        raw,sha=self.core._capsule(self.binding)
        with self.assertRaises(ValueError):decode_capsule(raw+b' ',sha)
        o=json.loads(raw);o['roles'][0]='sensitive';tamper=canonical_json(o)
        with self.assertRaises(PermissionError):decode_capsule(tamper,digest(tamper))
    def test_capsule_method_equivalence(self):
        from xtrust.domain.train_engine import analyze
        plan=generate_split(self.data,self.kinds,method='temporal')
        raw,sha=create_capsule(self.data,self.kinds,plan)
        for method,cols in [('profile',['x','y']),('summary',['x']),('acf',['x']),('pearson',['x','y'])]:
            r=analyze_capsule(raw,sha,method=method,columns=cols)
            old=analyze(self.data,self.kinds,plan,method=method,columns=cols)
            self.assertEqual(r['payload']['result'],old['payload']['result'])
        with self.assertRaises(PermissionError):analyze_capsule(raw,sha,method='profile',columns=['secret'])
    def test_process_science_and_metrics(self):
        r=self.run_action('Ingestion & Validation Queue','queue_submit',binding=self.binding,method='summary',columns=['x'])
        q=self.core._queue();done=q.wait(r['job'],60)
        self.assertEqual(done['state'],'COMPLETED',done)
        self.assertEqual(done['result']['payload']['result']['median'],35.5)
        self.assertGreater(done['profile']['peak_sampled_rss_bytes'],0)
        self.assertEqual(self.run_action('Compute & Memory Profiling','queue_status',job=r['job']),done)
        ev=self.run_action('Real-Time Event Log Stream','queue_events')
        self.assertEqual([x['state'] for x in ev['events']],['QUEUED','RUNNING','COMPLETED'])
        self.assertEqual(self.run_action('Real-Time Event Log Stream','queue_events',cursor=ev['cursor'])['events'],[])
    def test_process_validation(self):
        r=self.run_action('Ingestion & Validation Queue','queue_submit',binding=self.binding)
        done=self.core._queue().wait(r['job'],60)
        self.assertEqual(done['state'],'COMPLETED',done);self.assertEqual(done['result']['rows'],72)
        self.assertEqual(done['result']['capsule_sha256'],r['capsule_sha256'])
    def test_process_pre_cancel(self):
        from threading import Event
        from xtrust.application.projected_worker import _run
        raw,sha=self.core._capsule(self.binding);ev=Event();ev.set()
        self.assertIsNone(_run(raw,sha,'summary',['x'],{},ev,lambda _:self.fail('Progress after cancellation')))
    def test_queue_fail_bad_column(self):
        r=self.run_action('Ingestion & Validation Queue','queue_submit',binding=self.binding,method='summary',columns=['secret'])
        done=self.core._queue().wait(r['job'],60)
        self.assertEqual(done['state'],'FAILED');self.assertIsNone(done['result'])
    def test_health(self):
        r=self.run_action('Smart Advisor Health Checks','advisor_health')
        self.assertEqual(r['routed_tabs'],72);self.assertEqual(r['production_access'],'BLOCKED');self.assertFalse(r['auto_execute'])
    def test_proxy_route(self):
        # Balanced categorical cross-tab in train; unique time avoids duplicates.
        d=Dataset(('feature','label','time','protected'),tuple((str(i%2),i%3,i,str((i//2)%2)) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
        key=self.core._attach(d);binding=self.core.prepare(key,(Kind.TEXT,Kind.INTEGER,Kind.INTEGER,Kind.TEXT),'classification','temporal')['binding']
        r=self.run_action('Protected Attribute & Proxy Bias','proxy_association',binding=binding,protected='protected',feature='feature')
        self.assertEqual(r['payload']['n'],72);self.assertAlmostEqual(r['payload']['value'],0)
        self.assertEqual(r['sha256'],digest(canonical_json(r['payload'])))
        with self.assertRaises(PermissionError):self.run_action('Protected Attribute & Proxy Bias','proxy_association',binding=binding,protected='feature',feature='protected')
    def test_image_import_audit_foreign(self):
        from PIL import Image
        p=Path(self.tmp.name)/'image.png';Image.new('RGB',(6,4),(10,20,30)).save(p)
        sha=digest(p.read_bytes())
        r=self.run_action('Image Resolution & Color Balance','image_import',path=str(p),sha256=sha)
        self.assertEqual(r['profile']['channel_mean'],[10.,20.,30.])
        self.assertEqual(self.run_action('Artifact & Corruption Detection','image_verify',image=r['image']),r)
        with self.assertRaises(ValueError):self.run_action('Image Resolution & Color Balance','image_import',path=str(p),sha256='0'*64)
        other=self.projects.create('Other');foreign=_ProjectWorkbenchCore(self.projects,other['project'],other['revision'])
        with self.assertRaises(PermissionError):foreign._image_verify(r['image'])
    def test_vault_wrap_integrity_and_scope(self):
        from cryptography.hazmat.primitives.asymmetric import rsa,padding
        from cryptography.hazmat.primitives import serialization,hashes
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from xtrust.domain.vault_package import verify_vault
        a,b=(rsa.generate_private_key(public_exponent=65537,key_size=3072) for _ in range(2))
        pem=lambda k:k.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode('ascii')
        r=self.run_action('Holdout Vault','seal_vault',binding=self.binding,validation_public_pem=pem(a),test_public_pem=pem(b))
        self.assertEqual(r['release'],'BLOCKED')
        self.assertEqual(self.run_action('Access Control & Encryption','vault_audit',vault=r['vault']),r)
        rec=self.core._read_scoped(r['vault'],'vault');raw=self.core.store.read(rec['encrypted']);cap=self.core.store.read(rec['capsule'])
        obj=json.loads(raw);part=obj['test'];m=obj['partition_manifest']
        aad=canonical_json({'purpose':'xtrust.partition.v1','partition':'test','dataset':m['dataset'],'contract':m['contract'],'split':m['split']})
        oaep=padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=part['binding'].encode('ascii'))
        secret=b.decrypt(b64decode(part['wrapped_key']),oaep)
        plain=json.loads(AESGCM(secret).decrypt(b64decode(part['nonce']),b64decode(part['ciphertext']),aad))
        self.assertEqual(plain['indices'],list(range(96,120)))
        with self.assertRaises(ValueError):a.decrypt(b64decode(part['wrapped_key']),oaep)
        with self.assertRaises(ValueError):verify_vault(raw+b' ',digest(raw),cap)
        with self.assertRaises(ValueError):self.core._seal_vault(self.binding,pem(a),pem(a))
        other=self.projects.create('Other');foreign=_ProjectWorkbenchCore(self.projects,other['project'],other['revision'])
        with self.assertRaises(PermissionError):foreign._vault_audit(r['vault'])
    def test_scoped_artifact_wrong_kind(self):
        with self.assertRaises(PermissionError):self.core._image_verify(self.binding)
        with self.assertRaises(PermissionError):self.core._resolve_binding(self.key)

    def test_sealed_import_no_full_plaintext(self):
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
        from contextlib import closing
        pem=lambda k:k.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode('ascii')
        a,b=(rsa.generate_private_key(public_exponent=65537,key_size=3072) for _ in range(2))
        p=Path(self.tmp.name)/'sealed.csv'
        p.write_text('x,y,t,marker\n'+''.join(f'{i},{i*2},{i},HOLDOUT_ONLY_{i:03d}\n' for i in range(30)))
        result=self.run_action('Local & File Upload','import_sealed_csv',path=str(p),sha256=digest(p.read_bytes()),
            roles=['feature','target','time','sensitive'],kinds=['integer','integer','integer','text'],method='temporal',
            validation_public_pem=pem(a),test_public_pem=pem(b))
        self.assertFalse(result['full_snapshot_persisted'])
        self.assertEqual(result['g01_g02'],'PLAN_ONLY')
        self.assertEqual(self.run_action('Access Control & Encryption','vault_audit',vault=result['vault']),result)
        with closing(self.core.store.connect()) as db:
            for (payload,) in db.execute('SELECT payload FROM artifacts'):
                self.assertNotIn(b'HOLDOUT_ONLY_',payload)
        r=self.run_action('Ingestion & Validation Queue','queue_sealed',vault=result['vault'],method='summary',columns=['x'])
        done=self.core._queue().wait(r['job'],60)
        self.assertEqual(done['state'],'COMPLETED',done)
        self.assertEqual(done['result']['payload']['result']['median'],8.5)
        draft=self.run_action('Artifact & Run Binding','sealed_protocol_draft',vault=result['vault'],problem='regression',method='walk_forward',folds=3,metrics=['mae','rmse'])
        job=self.run_action('Ingestion & Validation Queue','sealed_cv_submit',protocol=draft['protocol'],models=['dummy','ridge'])['job']
        done=self.core._queue().wait(job,60)
        self.assertEqual(done['state'],'COMPLETED',done)
        saved=self.run_action('Ingestion & Validation Queue','sealed_cv_collect',job=job)
        self.assertEqual(saved,self.run_action('Artifact & Run Binding','sealed_cv_read',artifact=saved['artifact']))
        advice=self.run_action('Smart Advisor Health Checks','sealed_cv_advice',artifact=saved['artifact'])
        self.assertTrue(advice['baseline_available']);self.assertFalse(advice['auto_execute'])
        self.assertEqual(len(advice['comparisons']),2)
        with self.assertRaises(ValueError):self.core._cv_register(draft['protocol'],['ridge'],'mae')
        with self.assertRaises(ValueError):self.core._cv_register(draft['protocol'],['dummy','ridge'],'r2')
        reg=self.run_action('Artifact & Run Binding','sealed_cv_register',protocol=draft['protocol'],models=['dummy','ridge'],primary_metric='mae')
        job=self.run_action('Ingestion & Validation Queue','sealed_cv_run_registered',registration=reg['registration'])['job']
        self.assertEqual(self.core._queue().wait(job,60)['state'],'COMPLETED')
        report_key=self.run_action('Ingestion & Validation Queue','sealed_cv_collect',job=job)['artifact']
        report=self.run_action('Smart Advisor Health Checks','sealed_cv_registered_report',artifact=report_key)
        self.assertEqual(report['payload']['primary_metric'],'mae')
        self.assertEqual(report['sha256'],digest(canonical_json(report['payload'])))
        self.assertEqual(report['payload']['g04_g07'],'LOCKED')

        other=self.projects.create('Foreign CV');foreign=_ProjectWorkbenchCore(self.projects,other['project'],other['revision'])
        with self.assertRaises(PermissionError):foreign._cv_read(saved['artifact'])
        with self.assertRaises(PermissionError):foreign._cv_submit(draft['protocol'],['ridge'])


    def test_protocol_draft_time_only(self):
        r=self.run_action('Artifact & Run Binding','protocol_draft',binding=self.binding,problem='regression',method='walk_forward',folds=3,metrics=['rmse','mae'],gap=2)
        p=r['payload']
        self.assertEqual(p['g03'],'DRAFT_NOT_APPROVED');self.assertFalse(p['training_authorized'])
        for f in p['folds']:
            self.assertLess(max(f['train'])+2,min(f['validation']))
            self.assertLess(max(f['validation']),72)
        with self.assertRaises(PermissionError):
            self.run_action('Artifact & Run Binding','protocol_draft',binding=self.binding,problem='regression',method='kfold',folds=3,metrics=['rmse'])

class NativeProbeContractTests(unittest.TestCase):
    def test_fixed_probe_actual_worker(self):
        from xtrust.application.sandbox_worker_probe import run_probe
        raw=b'XTRUST SYNTHETIC V3 '+b'a'*32
        report=run_probe(raw)
        self.assertEqual(report['result']['payload']['result']['median'],29.5)
        self.assertEqual(report['scientific_access'],'BLOCKED')
        self.assertFalse(report['native_isolation_verified'])
        with self.assertRaises(ValueError):run_probe(b'not synthetic')
    def test_review_requires_exact_capsule_and_job(self):
        from xtrust.application.sandbox_worker_probe import probe_capsule
        from xtrust.infrastructure.sandbox_v3 import review
        raw,sha=probe_capsule()
        result=analyze_capsule(raw,sha,method='summary',columns=['x'])
        control={'nonce':'b'*32,'input_sha256':'a'*64}
        r={'schema':3,'purpose':'SYNTHETIC_ONLY',**control,'result':result,'profile':{'windows_job_assigned':True,'peak_sampled_rss_bytes':10},'scientific_access':'BLOCKED','native_isolation_verified':False}
        self.assertEqual(review(canonical_json(r),control)['status'],'REVIEW_REQUIRED')
        r['profile']['windows_job_assigned']=False
        with self.assertRaises(ValueError):review(canonical_json(r),control)
        r['profile']['windows_job_assigned']=True;r['result']['payload']['capsule_sha256']='0'*64
        r['result']['sha256']=digest(canonical_json(r['result']['payload']))
        with self.assertRaises(ValueError):review(canonical_json(r),control)
