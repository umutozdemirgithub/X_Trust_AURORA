import json
import tempfile
import unittest
from pathlib import Path
from xtrust.application.project_workbench import _ProjectWorkbenchCore,ProjectWorkbench,parse_request
from xtrust.domain.workbench_catalog import actions,tab_status
from xtrust.domain.data_intelligence import MODULES_V22
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.infrastructure.projects import Projects
from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind

class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.projects=Projects(Path(self.tmp.name)/'projects.db')
        self.project=self.projects.create('Research')
        self.core=_ProjectWorkbenchCore(self.projects,self.project['project'],self.project['revision'])
        self.data=Dataset(('x','y','t','private'),tuple((i,i*2+1,i,'p'+str(i)) for i in range(30)),(Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
        self.key=self.core._attach(self.data)
        self.kinds=(Kind.INTEGER,Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
    def run_action(self,tab,action,**args):
        return self.core.execute(tab,action,json.dumps(args))
    def prepare(self):
        return self.run_action('Artifact & Run Binding','prepare_analysis',dataset=self.key,kinds=[k.value for k in self.kinds],problem='regression',method='temporal')['binding']
    def test_routes_exact_catalog(self):
        rows=[t for m in MODULES_V22 for t in m.tabs]
        self.assertEqual(len(rows),72)
        self.assertEqual(len(set(rows)),72)
        self.assertEqual(sum(bool(actions(t)) for t in rows),72)
        for tab in rows:
            self.assertIn(tab_status(tab)['status'],('ROUTED_BLOCKED','NOT_ROUTED'))
        self.assertEqual(actions('Holdout Vault')[0]['action'],'seal_vault')
    def test_guard_first(self):
        with self.assertRaises(PermissionError):
            ProjectWorkbench().execute(None,None,None,'Local & File Upload','import_file','not json')
    def test_public_health_without_store(self):
        workbench=ProjectWorkbench()
        result=workbench.execute(None,None,None,'Smart Advisor Health Checks','advisor_health','{}')
        self.assertEqual(result['routed_tabs'],72)
        self.assertIsNone(result['datasets'])
        self.assertEqual(result['production_access'],'BLOCKED')
        self.assertIsNone(workbench._core)
    def test_catalog_distinguishes_diagnostic_from_scientific_routes(self):
        routes=[(t,r) for m in MODULES_V22 for t in m.tabs for r in tab_status(t)['routes']]
        available=[(t,r['action']) for t,r in routes if r['execution_status']=='DIAGNOSTIC_AVAILABLE']
        self.assertEqual(available,[('Smart Advisor Health Checks','advisor_health')])
        health=ProjectWorkbench().execute(None,None,None,'Smart Advisor Health Checks','advisor_health','{}')
        self.assertEqual(health['diagnostic_routes'],1)
        self.assertEqual(health['blocked_routes'],len(routes)-1)
        self.assertEqual(health['operational_tabs'],0)

    def test_health_inventory_matches_catalog_without_store(self):
        result=ProjectWorkbench().execute(None,None,None,'Smart Advisor Health Checks','advisor_health','{}')
        inventory=result['route_inventory']
        self.assertEqual(len(inventory),72)
        self.assertEqual(len({r['tab'] for r in inventory}),72)
        routes=[r for tab in inventory for r in tab['routes']]
        self.assertEqual(len(routes),result['diagnostic_routes']+result['blocked_routes'])
        for tab in inventory:
            self.assertEqual(tab['routes'],[{'action':r['action'],'execution_status':r['execution_status']} for r in tab_status(tab['tab'])['routes']])

    def test_public_health_rejects_extra_arguments(self):
        with self.assertRaises(ValueError):
            ProjectWorkbench().execute(None,None,None,'Smart Advisor Health Checks','advisor_health','{"dataset":"secret"}')
    def test_health_action_cannot_bypass_other_tab(self):
        with self.assertRaises(PermissionError):
            ProjectWorkbench().execute(None,None,None,'Holdout Vault','advisor_health','{}')
    def test_request_tab_binding(self):
        with self.assertRaises(ValueError): parse_request('Holdout Vault','summary','{}')
        with self.assertRaises(ValueError): parse_request('Robust Summary Statistics','summary','{"binding":"a","binding":"b","columns":["x"]}')
        with self.assertRaises(ValueError): parse_request('Robust Summary Statistics','summary','{"binding":"x","columns":["x"],"options":{"k":NaN}}')
        with self.assertRaises(ValueError): parse_request('Robust Summary Statistics','summary','{"binding":"x","columns":["x"],"extra":1}')
    def test_prepare_train_analysis(self):
        binding=self.prepare()
        r=self.run_action('Robust Summary Statistics','summary',binding=binding,columns=['x'])
        self.assertEqual(r['payload']['result']['median'],8.5)
        self.assertEqual(r['payload']['train_rows'],18)
        self.assertEqual(r['payload']['project_binding'],binding)
        self.assertEqual(r['sha256'],digest(canonical_json(r['payload'])))
    def test_sensitive_denied(self):
        with self.assertRaises(PermissionError): self.core.analyze(self.prepare(),'summary',['private'])
    def test_other_project_denied(self):
        binding=self.prepare()
        other=self.projects.create('Other')
        core=_ProjectWorkbenchCore(self.projects,other['project'],other['revision'])
        with self.assertRaises(PermissionError): core.analyze(binding,'summary',['x'])
        with self.assertRaises(PermissionError): core._data(self.key)
    def test_stale_project_denied(self):
        binding=self.prepare()
        self.projects.save(self.project['project'],'Updated','Expert',self.project['revision'])
        with self.assertRaises(ValueError): self.core.analyze(binding,'summary',['x'])
    def test_split_counts_only(self):
        r=self.run_action('Temporal / Rolling Window Splits','split_time',dataset=self.key,kinds=[k.value for k in self.kinds])
        self.assertEqual(r['train_rows'],18)
        self.assertNotIn('test',r)
        self.assertFalse(r['trusted'])
    def test_mask_attaches_new_snapshot(self):
        r=self.run_action('Anonymization & Masking','mask',dataset=self.key,columns=['private'])
        self.assertIsNone(self.core._data(r['dataset']).rows[0][-1])
        self.assertNotEqual(r['dataset'],self.key)
        self.assertEqual(self.core._data(self.key),self.data)
    def test_import_roles_split_analysis(self):
        p=Path(self.tmp.name)/'input.csv'
        p.write_text('x,y\n'+''.join(f'{i},{i*3}\n' for i in range(20)))
        r=self.run_action('Local & File Upload','import_file',path=str(p),format='csv')
        revised=self.run_action('Target & Entity Mapping','revise',dataset=r['dataset'],roles=['feature','target'],kinds=['integer','integer'])
        result=self.run_action('Artifact & Run Binding','prepare_analysis',dataset=revised['dataset'],kinds=['integer','integer'],problem='regression',method='random',seed=42)
        r=self.run_action('Robust Summary Statistics','mean_interval',binding=result['binding'],columns=['x'])
        self.assertEqual(r['payload']['result']['n'],12)
    def test_jsonl_materialized(self):
        p=Path(self.tmp.name)/'input.jsonl'
        p.write_text('{"x":1}\n{"x":2}\n')
        r=self.run_action('Streaming & API Ingestion','import_jsonl',path=str(p),columns=['x'])
        self.assertEqual(self.core._data(r['dataset']).rows,((1,),(2,)))
    def test_new_science(self):
        binding=self.prepare()
        for tab,method,opts in [
            ('Robust Summary Statistics','mean_interval',{'confidence':.9}),
            ('Robust Summary Statistics','bootstrap_mean',{'resamples':200,'method':'bca'}),
            ('Normality & Goodness-of-Fit','anderson_normal',{}),
            ('Normality & Goodness-of-Fit','normal_qq',{}),
            ('Multimodality & Zero-Inflation','kde',{'points':32})]:
            with self.subTest(method=method):
                r=self.run_action(tab,method,binding=binding,columns=['x'],options=opts)
                self.assertEqual(r['payload']['method'],method)
                self.assertEqual(r['sha256'],digest(canonical_json(r['payload'])))

    def test_project_reference_cas(self):
        r=self.run_action('Git-like Branching & Tagging','reference_move',dataset=self.key,name='main')
        modified=self.run_action('Anonymization & Masking','mask',dataset=self.key,columns=['private'])['dataset']
        r2=self.run_action('Git-like Branching & Tagging','reference_move',dataset=modified,name='main',expected_event=r['event'])
        with self.assertRaises(PermissionError):
            self.run_action('Time-Travel & Rollback','reference_move',dataset=self.key,name='main',expected_event=r['event'])
        r3=self.run_action('Time-Travel & Rollback','reference_move',dataset=self.key,name='main',expected_event=r2['event'])
        self.assertEqual(r3['dataset'],self.key)
    def test_lineage_restricts_project(self):
        modified=self.run_action('Anonymization & Masking','mask',dataset=self.key,columns=['private'])['dataset']
        # A child artifact not attached to this revision must not be returned.
        foreign=self.core.registry.put(self.data,parent=self.key)
        self.assertNotEqual(foreign,modified)
        r=self.run_action('Downstream Impact Map','downstream',dataset=self.key)
        self.assertEqual(r['reachable'],[modified])
        self.assertEqual(self.run_action('Upstream Source Tracking','upstream',dataset=modified)['reachable'],[self.key])
    def test_catalog_search(self):
        self.assertEqual(self.run_action('Domain Tags & Semantic Search','search_attached',query='private')[0]['id'],self.key)
        self.assertEqual(self.run_action('Domain Tags & Semantic Search','search_attached',query='missing'),[])

    def test_declared_schema_mismatch(self):
        with self.assertRaises(ValueError): self.core.prepare(self.key,(Kind.TEXT,*self.kinds[1:]),'regression','temporal')
    def test_partition_package_train_only(self):
        from xtrust.domain.partition_envelopes import package_partitions
        from xtrust.domain.split_generation import generate_split
        from xtrust.domain.dataset_contract import bind_contract
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.exceptions import InvalidTag
        p=generate_split(self.data,self.kinds,method='temporal')
        k1,k2=bytes(32),bytes([1])*32
        package=package_partitions(self.data,self.kinds,p,k1,k2)
        self.assertEqual(package.train.columns,('x','y','t'))
        self.assertEqual([r[0] for r in package.train.rows],list(range(18)))
        self.assertEqual(package.manifest_sha256,digest(package.manifest))
        c=bind_contract(self.data,self.kinds)
        aad=canonical_json({'purpose':'xtrust.partition.v1','partition':'test','dataset':self.data.version_hash,'contract':c.contract_hash,'split':p.split_hash})
        self.assertEqual(json.loads(AESGCM(k2).decrypt(package.test.nonce,package.test.ciphertext,aad))['indices'],list(p.test))
        with self.assertRaises(InvalidTag): AESGCM(k1).decrypt(package.test.nonce,package.test.ciphertext,aad)
        with self.assertRaises(ValueError): package_partitions(self.data,self.kinds,p,k1,k1)

    def test_contract_roles_reject_overlap(self):
        from xtrust.domain.validation import data_contract
        c={'dataset':'a'*64,'columns':['x','y'],'features':['x'],'targets':['y'],'problem':'regression','sensitive_columns':['x']}
        self.assertFalse(data_contract(canonical_json(c)))
        c['sensitive_columns']=['unknown']
        self.assertFalse(data_contract(canonical_json(c)))
