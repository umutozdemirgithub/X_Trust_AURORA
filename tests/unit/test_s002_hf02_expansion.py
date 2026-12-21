import json
import sqlite3
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from xtrust.domain.science_expansion import (fuzzy_duplicates,label_conflicts,embedding_shift,proxy_association,inspect_image,rolling_windows)
from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind
from xtrust.domain.dataset_contract import bind_contract,plan_split
from xtrust.domain.train_engine import analyze
from xtrust.domain.component_inventory import component_inventory
from xtrust.domain.hub_lineage import trace_lineage,bind_run,search_cards
from xtrust.domain.artifacts import digest,canonical_json
from xtrust.infrastructure.dataset_registry import DatasetRegistry
from xtrust.infrastructure.dataset_history import DatasetHistory
from xtrust.infrastructure.store import Store
from xtrust.infrastructure.sandbox_v2 import decode,collect
from xtrust.application.data_hub import DataHub

class ScienceHF02(unittest.TestCase):
    def test_fuzzy(self):
        r=fuzzy_duplicates(['Cat  hotel','cat hotel','completely different'])
        self.assertEqual(len(r['pairs']),1);self.assertEqual(r['pairs'][0]['similarity'],1)
        with self.assertRaises(ValueError): fuzzy_duplicates(['x']*301)
    def test_label_conflict(self):
        r=label_conflicts([(1,'a'),(1,'b'),(1,'a'),(2,'a')])
        self.assertEqual(r['conflicting_groups'],1);self.assertEqual(r['minimum_disagreements'],1)
    def test_embedding_shift(self):
        r=embedding_shift([[0,1]]*3+[[3,5]]*3)
        self.assertAlmostEqual(r['centroid_l2'],5)
    def test_image(self):
        from PIL import Image
        b=BytesIO();Image.new('RGB',(4,3),(10,20,30)).save(b,format='PNG')
        raw=b.getvalue();r=inspect_image(raw,digest(raw))
        self.assertEqual(r['channel_mean'],[10,20,30]);self.assertEqual(r['width'],4)
        for bad in (b'bad',raw[:30]):
            with self.assertRaises(ValueError): inspect_image(bad)
        with self.assertRaises(ValueError): inspect_image(raw,'0'*64)
    def test_protected_aggregate_suppression(self):
        rows=tuple((g,f,i) for g in ('A','B') for f in ('X','Y') for i in range(12))
        d=Dataset(('protected','feature','id'),rows,(Role.SENSITIVE,Role.FEATURE,Role.ID))
        k=(Kind.TEXT,Kind.TEXT,Kind.INTEGER)
        train=tuple(i for i,r in enumerate(rows) if r[2]<10)
        val=tuple(i for i,r in enumerate(rows) if r[2]==10)
        test=tuple(i for i,r in enumerate(rows) if r[2]==11)
        p=plan_split(d,bind_contract(d,k),train,val,test,method='random')
        r=proxy_association(d,k,p,protected='protected',feature='feature')
        self.assertAlmostEqual(r['value'],0);self.assertEqual(r['n'],40)
        self.assertNotIn('A',r);self.assertNotIn('X',r)
        with self.assertRaises(ValueError): proxy_association(d,k,p,protected='protected',feature='feature',min_group=11)
        with self.assertRaises(PermissionError): proxy_association(d,k,p,protected='feature',feature='protected')
    def test_train_only_rolling(self):
        d=Dataset(('x','time'),tuple((i,i) for i in range(20)),(Role.FEATURE,Role.TIME))
        k=(Kind.INTEGER,Kind.INTEGER);p=plan_split(d,bind_contract(d,k),tuple(range(12)),(12,13,14,15),(16,17,18,19),method='temporal')
        r=rolling_windows(d,k,p,initial=4,validation=2,gap=1)
        self.assertFalse(r['trusted'])
        for fold in r['folds']:
            self.assertLess(max(fold['train'])+1,min(fold['validation']))
            self.assertTrue(set(fold['validation'])<=set(p.train))
        r=analyze(d,k,p,method='embedding_shift',columns=['x'])
        self.assertAlmostEqual(r['payload']['result']['centroid_l2'],6)
    def test_train_label_and_fuzzy(self):
        d=Dataset(('x','y','id'),(('A','yes',1),('A','no',2),('a','yes',3),('B','yes',4),('C','no',5),('D','no',6)),(Role.FEATURE,Role.TARGET,Role.ID))
        k=(Kind.TEXT,Kind.TEXT,Kind.INTEGER);p=plan_split(d,bind_contract(d,k),(0,1,2,3),(4,),(5,),method='random')
        self.assertEqual(analyze(d,k,p,method='label_conflicts',columns=['x','y'])['payload']['result']['conflicting_groups'],1)
        self.assertEqual(len(analyze(d,k,p,method='fuzzy_duplicates',columns=['x'])['payload']['result']['pairs']),3)
    def test_inventory_no_false_completion(self):
        r=component_inventory()
        self.assertEqual(len(r),72)
        self.assertEqual(sum(bool(x['components']) for x in r if x['workspace']=='Scientific Data Analysis'),40)
        self.assertFalse(any(x['operational_tab_complete'] for x in r))
    def test_facades_block_before_store_or_decode(self):
        hub=DataHub(None)
        for call in (lambda:hub.image_profile(b'invalid'),lambda:hub.lineage('bad'),lambda:hub.version_move('x','bad'),lambda:hub.version_tag('x','bad'),lambda:hub.rolling_plan('x',(),None),lambda:hub.proxy_audit('x',(),None)):
            with self.assertRaises(PermissionError):call()

class HistoryHF02(unittest.TestCase):
    def test_refs_tags_rollback_and_lineage(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'db'); reg=DatasetRegistry(store); h=DatasetHistory(store)
            a=reg.put(Dataset(('x',),((1,),),(Role.FEATURE,)))
            b=reg.put(Dataset(('x',),((2,),),(Role.FEATURE,)),parent=a)
            p=h.move('main',a);q=h.move('main',b,expected_event=p['event'])
            with self.assertRaises(PermissionError): h.move('main',a,expected_event=p['event'])
            r=h.move('main',a,expected_event=q['event'])
            self.assertEqual(h.head('main'),r);self.assertNotEqual(r['event'],p['event'])
            self.assertEqual(h.tag('v1',a),a)
            with self.assertRaises(sqlite3.IntegrityError): h.tag('v1',b)
            self.assertIn(b,h.trace(a)['reachable'])
            self.assertIn(a,h.trace(b,direction='upstream')['reachable'])
    def test_hub_metadata(self):
        a,b,c=[digest(x) for x in (b'a',b'b',b'c')]
        self.assertEqual(trace_lineage([(a,b),(b,c)],a)['reachable'],sorted([b,c]))
        self.assertEqual(trace_lineage([(a,b),(b,c)],c,direction='upstream')['reachable'],sorted([a,b]))
        self.assertFalse(bind_run(a,b,c,{'alpha':1})['authorization'])
        self.assertEqual(search_cards([{'id':a,'name':'Solar irradiance','tags':['energy']}],'solar energy')[0]['id'],a)

class SandboxHF02(unittest.TestCase):
    def fixture(self):
        return {'schema':2,'purpose':'SYNTHETIC_ONLY','nonce':'test','input_sha256':digest(b'in'),
                'input_write_denied':True,'unmapped_canary_read_denied':True,'unmapped_canary_write_denied':True,
                'child_canary_read_denied':True,'default_route_count':0,'guest_admin':True,'guest_identity':'Guest','scientific_access':'BLOCKED'}
    def test_decode_tamper(self):
        data=self.fixture();self.assertEqual(decode(canonical_json(data),'test',digest(b'in')),data)
        for key,value in [('nonce','other'),('scientific_access','AVAILABLE'),('guest_admin',1),('default_route_count',-1),('input_sha256','bad')]:
            with self.assertRaises(ValueError): decode(canonical_json({**data,key:value}),'test',digest(b'in'))
        with self.assertRaises(ValueError): decode(b'{"schema":2,"schema":2}','test',digest(b'in'))
    def test_collect_cannot_unlock(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p); stage=root/'xtrust-probe-test'; outside=root/'xtrust-unmapped-test';evidence=root/'evidence'
            (stage/'input').mkdir(parents=True);(stage/'output').mkdir();outside.mkdir();evidence.mkdir()
            canary=outside/'canary.bin';config=stage.with_suffix('.wsb')
            (stage/'input'/'probe.bin').write_bytes(b'in');canary.write_bytes(b'canary');config.write_bytes(b'config')
            (stage/'output'/'observation-v2.json').write_bytes(canonical_json(self.fixture()))
            (evidence/'host-control.json').write_bytes(canonical_json({'stage':str(stage),'canary':str(canary),'config':str(config),'nonce':'test','input_sha256':digest(b'in'),'canary_sha256':digest(b'canary'),'config_sha256':digest(b'config')}))
            r=collect(evidence)
            self.assertEqual(r['status'],'REVIEW_REQUIRED');self.assertEqual(r['scientific_access'],'BLOCKED')
            self.assertFalse(r['native_isolation_verified']);self.assertEqual(r['network_denied'],'NOT QUALIFIED')

class ConnectorHF02(unittest.TestCase):
    def test_jsonl_and_object(self):
        from xtrust.domain.connector_payloads import decode_jsonl,checked_object
        blob=b'{"x":1}\n{"x":2}\n'
        self.assertEqual(decode_jsonl(checked_object(blob,expected_sha256=digest(blob)),('x',)).rows,((1,),(2,)))
        with self.assertRaises(ValueError): decode_jsonl(b'{"x":1,"x":2}',('x',))
        with self.assertRaises(ValueError): checked_object(blob,expected_sha256='0'*64)
    def test_sqlite_materialized(self):
        from contextlib import closing
        from xtrust.domain.connector_payloads import decode_sqlite
        with closing(sqlite3.connect(':memory:')) as db,db:
            db.execute('CREATE TABLE samples(x INTEGER,y TEXT)')
            db.execute('INSERT INTO samples VALUES (1,"a"),(2,"b")')
            db.execute('CREATE VIEW unsafe AS SELECT * FROM samples')
            raw=db.serialize()
        self.assertEqual(decode_sqlite(raw,'samples').rows,((1,'a'),(2,'b')))
        for bad in ('unsafe','samples"; DROP TABLE samples;--'):
            with self.assertRaises(ValueError):decode_sqlite(raw,bad)
    def test_actual_validation_job(self):
        from xtrust.application.validation_queue import ValidationQueue
        d=Dataset(('x',),((1,),(None,),(1,)),(Role.FEATURE,))
        q=ValidationQueue()
        try:
            with self.assertRaises(PermissionError): q.submit(d)
            key=q._submit_internal(d)
            r=q.wait(key,5)
            self.assertEqual(r['state'],'COMPLETED')
            self.assertEqual(r['result']['missing_count'],1)
            self.assertEqual(r['result']['duplicates'],1)
            self.assertEqual([e.state for e in q.events()],['QUEUED','RUNNING','COMPLETED'])
            self.assertEqual(q.health()['partial_component_tabs'],72)
        finally:q.close()
