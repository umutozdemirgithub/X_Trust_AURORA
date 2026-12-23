"""Project/revision-bound orchestration. Public service denies before IO.

Internal core exists for deterministic contract tests; do not expose it to Qt.
Current persistence is not an OS boundary and saves a legacy full snapshot,
therefore production access must remain disabled.
"""
import json
from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.domain.dataset import Role
from xtrust.domain.schema import Kind,validate_typed_schema
from xtrust.domain.gates import Gate,valid_hash
from xtrust.domain.provenance import Snapshot
from xtrust.domain.workbench_catalog import actions
from xtrust.application.execution_policy import ExecutionPolicy, Operation
from xtrust.application.scientific_service import _BranchAnalysisCore

def parse_request(tab, action, raw):
    route=next((a for a in actions(tab) if a['action']==action),None)
    if route is None: raise ValueError('Action does not belong to selected tab')
    if type(raw) is not str or len(raw)>65536: raise ValueError('Request budget')
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result: raise ValueError('Duplicate request property')
            result[k]=v
        return result
    def invalid_constant(v): raise ValueError('Nonfinite request constant')
    args=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_constant)
    if type(args) is not dict or not set(route['required'])<=set(args)<=set(route['required']+route['optional']):
        raise ValueError('Missing or unexpected request parameters')
    return args

class _ProjectWorkbenchCore:
    def __init__(self, projects, project, revision):
        from xtrust.infrastructure.project_datasets import ProjectDatasets
        self.projects=projects
        self.project=project
        self.revision=revision
        self.attachments=ProjectDatasets(projects)
        self.store=projects.store
        self.registry=self.attachments.registry
        self._job_queue=None
        self._cv_jobs={}
        self._research_jobs={}
        with closing(self.store.connect()) as db,db:
            db.execute("""CREATE TABLE IF NOT EXISTS workbench_artifacts(
                project TEXT NOT NULL REFERENCES projects(id),
                revision TEXT NOT NULL REFERENCES artifacts(id),
                kind TEXT NOT NULL, artifact TEXT NOT NULL REFERENCES artifacts(id),
                PRIMARY KEY(project,revision,kind,artifact))""")

    def _register_scoped(self,db,kind,key):
        db.execute('INSERT OR IGNORE INTO workbench_artifacts VALUES (?,?,?,?)',(self.project,self.revision,kind,key))

    def _read_scoped(self,key,kind):
        if not valid_hash(key):raise ValueError('Invalid artifact identity')
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN')
            self.projects._expect(db,self.project,self.revision)
            if db.execute('SELECT 1 FROM workbench_artifacts WHERE project=? AND revision=? AND kind=? AND artifact=?',(self.project,self.revision,kind,key)).fetchone() is None:
                raise PermissionError('Artifact not attached to current project and kind')
            return json.loads(self.store.read_in_transaction(db,key))

    def close(self):
        if self._job_queue is not None:
            self._job_queue.close()
            self._job_queue=None
            self._cv_jobs.clear()
            self._research_jobs.clear()

    def _queue(self):
        from .projected_worker import ProjectedJobQueue
        if self._job_queue is None:self._job_queue=ProjectedJobQueue()
        return self._job_queue

    def _verified(self,binding):
        svc,branch,kinds=self._resolve_binding(binding)
        data,plan,records=svc._verified_plan(branch,kinds)
        return data,kinds,plan,records

    def _capsule(self,binding):
        from xtrust.domain.train_capsule import create_capsule
        data,kinds,plan,_=self._verified(binding)
        return create_capsule(data,kinds,plan)

    def _seal_vault(self,binding,validation_public_pem,test_public_pem):
        from xtrust.domain.vault_package import seal_vault,verify_vault
        data,kinds,plan,_=self._verified(binding)
        capsule,encrypted=seal_vault(data,kinds,plan,validation_public_pem,test_public_pem)
        verified=verify_vault(encrypted,digest(encrypted),capsule)
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            self.projects._expect(db,self.project,self.revision)
            capsule_key=self.store.put_in_transaction(db,capsule,(binding,))
            encrypted_key=self.store.put_in_transaction(db,encrypted,(binding,))
            record={'format':'xtrust.project.vault.v1','project':self.project,'revision':self.revision,'binding':binding,
                    'capsule':capsule_key,'encrypted':encrypted_key}
            key=self.store.put_in_transaction(db,canonical_json(record),(binding,capsule_key,encrypted_key,self.revision))
            self._register_scoped(db,'vault',key)
        return {'vault':key,**verified}

    def _import_sealed_csv(self,path,sha256,roles,kinds,method,validation_public_pem,test_public_pem,
                           delimiter=',',sheet='Sheet1',**split_options):
        """Internal one-way ingestion; no full snapshot, row IDs or private keys persisted."""
        from xtrust.infrastructure.sandbox_launcher import _bounded_read
        from .guided_import import decode_selected
        from xtrust.domain.schema import convert_schema
        from xtrust.domain.dataset import Dataset
        from xtrust.domain.dataset_contract import bind_contract
        from xtrust.domain.split_generation import generate_split
        from xtrust.domain.vault_package import seal_vault,verify_vault
        if not valid_hash(sha256):raise ValueError('Expected source digest required')
        raw=_bounded_read(Path(path),4_000_000)
        if digest(raw)!=sha256:raise ValueError('CSV source digest mismatch')
        initial=decode_selected(raw,path,delimiter,sheet)
        typed=convert_schema(Dataset(initial.columns,initial.rows,tuple(Role(r) for r in roles)),tuple(Kind(k) for k in kinds))
        kinds=tuple(Kind(k) for k in kinds)
        c=bind_contract(typed,kinds)
        if not c.features or not c.targets:raise ValueError('Feature and target roles required')
        plan=generate_split(typed,kinds,method=method,**split_options)
        capsule,encrypted=seal_vault(typed,kinds,plan,validation_public_pem,test_public_pem)
        verified=verify_vault(encrypted,digest(encrypted),capsule)
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE');self.projects._expect(db,self.project,self.revision)
            capsule_key=self.store.put_in_transaction(db,capsule,(self.revision,))
            encrypted_key=self.store.put_in_transaction(db,encrypted,(self.revision,))
            record={'format':'xtrust.project.sealed.v1','project':self.project,'revision':self.revision,'source_sha256':sha256,
                    'capsule':capsule_key,'encrypted':encrypted_key}
            key=self.store.put_in_transaction(db,canonical_json(record),(capsule_key,encrypted_key,self.revision))
            self._register_scoped(db,'sealed_vault',key)
        verified['note']='Sealed ingestion persisted no full plaintext snapshot; integrity only, not OS isolation or key custody qualification.'
        return {'vault':key,'source_sha256':sha256,'full_snapshot_persisted':False,'g01_g02':'PLAN_ONLY',**verified}

    def _sealed_capsule(self,vault):
        from xtrust.domain.vault_package import verify_vault
        obj=self._read_scoped(vault,'sealed_vault')
        if set(obj)!={'format','project','revision','source_sha256','capsule','encrypted'} or obj['format']!='xtrust.project.sealed.v1' or (obj['project'],obj['revision'])!=(self.project,self.revision) or not valid_hash(obj['source_sha256']):raise PermissionError('Sealed vault binding mismatch')
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN')
            if self.store.parents(db,vault)!=sorted({obj['capsule'],obj['encrypted'],self.revision}) or any(self.store.parents(db,obj[k])!=[self.revision] for k in ('capsule','encrypted')):
                raise PermissionError('Sealed vault lineage mismatch')
        capsule=self.store.read(obj['capsule']);raw=self.store.read(obj['encrypted'])
        result=verify_vault(raw,digest(raw),capsule)
        result['note']='Sealed ingestion persisted no full plaintext snapshot; integrity only, not OS isolation or key custody qualification.'
        return capsule,{'vault':vault,'source_sha256':obj['source_sha256'],'full_snapshot_persisted':False,'g01_g02':'PLAN_ONLY',**result}

    def _sealed_hub_view(self, action, vault):
        from xtrust.domain.train_capsule import decode_capsule
        raw, info = self._sealed_capsule(vault)
        data, kinds, meta = decode_capsule(raw, info['capsule_sha256'])
        fields = [{'name': n, 'kind': k.value, 'role': r.value}
                  for n, k, r in zip(data.columns, kinds, data.roles)]
        views = {
            'sealed_schema': {'columns': fields, 'contract_hash': meta['contract_hash']},
            'sealed_roles': {'columns': fields},
            'sealed_snapshot': {'projection_hash': meta['projection_hash'], 'capsule_sha256': info['capsule_sha256']},
            'sealed_source': {'source_sha256': info['source_sha256'], 'dataset_hash': meta['dataset_hash']},
            'sealed_lineage': {k: meta[k] for k in ('dataset_hash','contract_hash','split_hash','projection_hash')},
            'sealed_dictionary': {'columns': fields},
            'sealed_quality': {'quality': data.quality()},
            'sealed_partition_status': {k: info[k] for k in ('validation_rows','test_rows','release','status')},
        }
        return {'vault': vault, 'scope': 'TRAIN_PROJECTION_METADATA', 'train_rows': len(data.rows),
                'authorization': False, **views[action]}

    def _sealed_gate_review(self, vault, registration=None, artifact=None):
        """Review verified lineage without granting a gate or releasing holdout."""
        raw, info = self._sealed_capsule(vault)
        from xtrust.domain.train_capsule import decode_capsule
        _, _, meta = decode_capsule(raw, info['capsule_sha256'])
        gates = [{'gate': 'G01', 'status': 'EVIDENCE_VERIFIED', 'evidence': meta['contract_hash']},
                 {'gate': 'G02', 'status': 'EVIDENCE_VERIFIED', 'evidence': meta['split_hash']},
                 {'gate': 'G03', 'status': 'PENDING', 'evidence': None}]
        if artifact is not None and registration is None:
            raise ValueError('Registration required for result review')
        if registration is not None:
            rec, _, _, _ = self._registered_request(registration)
            protocol = self._read_cv('sealed_protocol', rec['parent'])
            if protocol['parent'] != vault:
                raise PermissionError('Registration belongs to another vault')
            gates[2] = {'gate': 'G03', 'status': 'DRAFT_VERIFIED', 'evidence': registration}
            if artifact is not None:
                result = self._read_cv('sealed_cv_registered_result', artifact)
                if result['parent'] != registration:
                    raise PermissionError('Result belongs to another registration')
                self._cv_registered_report(artifact)
                gates[2]['result_evidence'] = artifact
        gates.extend({'gate': f'G{i:02}', 'status': 'LOCKED', 'evidence': None} for i in range(4, 8))
        payload = {'vault': vault, 'project': self.project, 'revision': self.revision,
                   'gates': gates, 'approved_prefix': 0, 'holdout_release': 'BLOCKED'}
        return {'payload': payload, 'sha256': digest(canonical_json(payload))}

    def _sealed_candidate_review(self, artifact):
        """Rank preregistered candidates, without approving G04 or opening holdout."""
        report = self._cv_registered_report(artifact)['payload']
        metric = report['primary_metric']
        lower = metric in ('mae', 'rmse', 'log_loss')
        ranked = sorted(({'model': entry['model'], **entry['summary'][metric]}
                         for entry in report['scores']),
                        key=lambda entry: (entry['mean'] if lower else -entry['mean'], entry['model']))
        best = ranked[0]['mean']
        tied = [entry['model'] for entry in ranked if entry['mean'] == best]
        payload = {'artifact': artifact, 'registration': report['registration'],
                   'primary_metric': metric, 'direction': 'min' if lower else 'max',
                   'ranking': ranked, 'leading_candidates': tied,
                   'status': 'REVIEW_ONLY', 'champion': None, 'holdout_release': 'BLOCKED'}
        return {'payload': payload, 'sha256': digest(canonical_json(payload))}

    def _sealed_selection_record(self, artifact, model):
        """Record an explicit leading-candidate choice; not a gate approval."""
        review = self._sealed_candidate_review(artifact)
        if model not in review['payload']['leading_candidates']:
            raise ValueError('Selection must be a leading registered candidate')
        proof = {'model': model, 'ranking_sha256': review['sha256'],
                 'registration': review['payload']['registration'],
                 'primary_metric': review['payload']['primary_metric'],
                 'status': 'SELECTION_RECORDED_NOT_APPROVED', 'holdout_release': 'BLOCKED'}
        key = self._save_cv('sealed_selection', artifact, proof)
        return {'selection': key, **proof}

    def _sealed_lock_draft(self, selection):
        """Bind a prospective final protocol to the verified selection and CV receipt."""
        rec = self._read_cv('sealed_selection', selection)
        review = self._sealed_candidate_review(rec['parent'])
        proof = rec['proof']
        if (proof['ranking_sha256'] != review['sha256'] or
            proof['model'] not in review['payload']['leading_candidates'] or
            proof['registration'] != review['payload']['registration'] or
            proof['primary_metric'] != review['payload']['primary_metric']):
            raise PermissionError('Selection evidence mismatch')
        payload = {'selection': selection, 'result_artifact': rec['parent'],
                   'model': proof['model'], 'registration': proof['registration'],
                   'primary_metric': proof['primary_metric'],
                   'status': 'LOCK_DRAFT_NOT_APPROVED', 'holdout_release': 'BLOCKED'}
        key = self._save_cv('sealed_lock_draft', selection, payload)
        return {'lock_draft': key, **payload}

    def _sealed_lock_review(self, lock_draft):
        """Revalidate the complete prospective lock and its upstream evidence."""
        rec = self._read_cv('sealed_lock_draft', lock_draft)
        expected = self._sealed_lock_draft(rec['parent'])
        if expected['lock_draft'] != lock_draft or rec['proof'] != {k: v for k, v in expected.items() if k != 'lock_draft'}:
            raise PermissionError('Lock evidence mismatch')
        registration = self._read_cv('sealed_cv_registration', rec['proof']['registration'])
        protocol = self._read_cv('sealed_protocol', registration['parent'])
        review = self._sealed_gate_review(protocol['parent'], rec['proof']['registration'], rec['proof']['result_artifact'])
        payload = {'lock_draft': lock_draft, 'selection': rec['parent'],
                   'upstream_review_sha256': review['sha256'], 'model': rec['proof']['model'],
                   'status': 'EVIDENCE_VERIFIED_NOT_APPROVED', 'holdout_release': 'BLOCKED'}
        return {'payload': payload, 'sha256': digest(canonical_json(payload))}

    def _sealed_approve_prefix(self, lock_draft, review_sha256, confirm):
        """Explicit local research approval of G01–G05; never releases holdout."""
        if confirm is not True:
            raise ValueError('Explicit approval required')
        review = self._sealed_lock_review(lock_draft)
        if review['sha256'] != review_sha256:
            raise PermissionError('Approval review mismatch')
        from xtrust.domain.gates import Gate, GateRecord
        previous = lock_draft
        records = []
        for gate in list(Gate)[:5]:
            evidence = digest(canonical_json({'review': review_sha256, 'gate': int(gate)}))
            record = GateRecord(gate, previous, evidence, True)
            records.append({'gate': int(gate), 'dependency': previous, 'evidence': evidence,
                            'identity': record.identity, 'passed': True})
            previous = record.identity
        proof = {'review_sha256': review_sha256, 'records': records, 'approved_prefix': 5,
                 'profile': 'TRUSTED_LOCAL_RESEARCH', 'holdout_release': 'BLOCKED'}
        key = self._save_cv('sealed_prefix_approval', lock_draft, proof)
        return {'approval': key, **proof}

    def _sealed_final_evaluate(self, approval, private_key, confirm):
        """Internal trusted-local entry; key is an object, never a JSON parameter.

        Consume the vault before scoring. Failure is terminal, including a crash.
        This is a local database ledger, not rollback-resistant custody.
        """
        if confirm is not True:
            raise ValueError('Explicit final evaluation confirmation required')
        rec = self._read_cv('sealed_prefix_approval', approval)
        review = self._sealed_lock_review(rec['parent'])
        expected = self._sealed_approve_prefix(rec['parent'], review['sha256'], True)
        if expected['approval'] != approval:
            raise PermissionError('Approval evidence mismatch')
        lock = self._read_cv('sealed_lock_draft', rec['parent'])['proof']
        registration, capsule, sha, options = self._registered_request(lock['registration'])
        protocol = self._read_cv('sealed_protocol', registration['parent'])
        vault = protocol['parent']
        self._sealed_capsule(vault)
        obj = self._read_scoped(vault, 'sealed_vault')
        raw = self.store.read(obj['encrypted'])
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        if not isinstance(private_key, rsa.RSAPrivateKey):
            raise ValueError('RSA private key required')
        public = private_key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        if digest(public) != json.loads(raw)['test']['custodian_sha256']:
            raise PermissionError('Test custodian mismatch')
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            self.projects._expect(db, self.project, self.revision)
            db.execute('CREATE TABLE IF NOT EXISTS final_consumption (encrypted TEXT PRIMARY KEY, approval TEXT NOT NULL)')
            if db.execute('SELECT 1 FROM final_consumption WHERE encrypted=?', (obj['encrypted'],)).fetchone():
                raise PermissionError('Test partition already consumed')
            db.execute('INSERT INTO final_consumption VALUES (?,?)', (obj['encrypted'], approval))
        from xtrust.domain.final_evaluation import evaluate_final
        result = evaluate_final(raw, digest(raw), capsule, sha, options, lock['model'], private_key)
        key = self._save_cv('sealed_final_result', approval, result)
        return {'artifact': key, **result}

    def _sealed_final_from_file(self, approval, key_path, confirm):
        # Only an external key file path crosses the JSON interface, never PEM bytes.
        if confirm is not True:
            raise ValueError('Explicit final evaluation confirmation required')
        self._read_cv('sealed_prefix_approval', approval)
        if type(key_path) is not str or not key_path or not Path(key_path).is_absolute():
            raise ValueError('Absolute custodian key path required')
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
        with Path(key_path).open('rb') as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError('Custodian key exceeds size budget')
        key = load_pem_private_key(raw, password=None)
        return self._sealed_final_evaluate(approval, key, confirm)

    def _sealed_archive(self, artifact):
        from xtrust.domain.gates import GateRecord
        rec = self._read_cv('sealed_final_result', artifact)
        result = rec['proof']
        if digest(canonical_json(result['payload'])) != result['sha256']:
            raise PermissionError('Final result digest mismatch')
        approval = self._read_cv('sealed_prefix_approval', rec['parent'])
        previous = approval['proof']['records'][-1]['identity']
        g6 = GateRecord(Gate.FINAL_EVALUATION, previous, artifact, True)
        payload = {'approval': rec['parent'], 'final_result': artifact, 'result': result,
                   'g06': g6.identity, 'profile': 'TRUSTED_LOCAL_RESEARCH'}
        evidence = digest(canonical_json(payload))
        payload['g07'] = GateRecord(Gate.ARCHIVE, g6.identity, evidence, True).identity
        key = self._save_cv('sealed_archive', artifact, payload)
        return {'archive': key, **payload}

    def _research_journal(self):
        from xtrust.domain.research_audit import ResearchJournal
        return ResearchJournal(self.store.path)

    def _research_submit(self,vault,options):
        from uuid import uuid4
        from xtrust.domain.research_studio import prepare_request
        from xtrust.domain.research_planner import _hash
        raw,info=self._sealed_capsule(vault)
        sha=info['capsule_sha256']
        options=json.loads(canonical_json(options))
        record,_,_,_=prepare_request(raw,sha,options)
        if len(self._research_jobs)>=32:
            # Never silently evict a pending job or its audit context.
            finished=[j for j,r in self._research_jobs.items() if r.get('terminal')]
            if not finished: raise ValueError('Collect outstanding research jobs first')
            self._research_jobs.pop(finished[0])
        base=dict(run_id=uuid4().hex,project=self.project,revision=self.revision,
                  vault=vault,scope='TRAIN_CAPSULE_INTERNAL',plan_digest=record.digest,
                  capsule_digest=sha,request_digest=_hash(options))
        journal=self._research_journal()
        journal.append(dict(base,status='started',timestamp=datetime.now(timezone.utc).isoformat()))
        try:
            job=self._queue()._submit(raw,sha,'__research_internal__',[],options)
        except Exception as exc:
            journal.append(dict(base,status='failed',error_type=type(exc).__name__,timestamp=datetime.now(timezone.utc).isoformat()))
            raise
        self._research_jobs[job]=dict(base=base,options=options)
        return dict(job=job,run_id=base['run_id'],plan_digest=record.digest,
                    capsule_sha256=sha,authorization=False,os_isolation_verified=False)

    def _research_status(self,job):
        from xtrust.domain.research_studio import validate_receipt
        from xtrust.domain.research_planner import _hash
        from xtrust.domain.research_workflow import advise
        if job not in self._research_jobs:
            raise PermissionError('Unknown scoped research job')
        with closing(self.store.connect()) as db,db:
            self.projects._expect(db,self.project,self.revision)
        ctx=self._research_jobs[job]
        if 'terminal' in ctx:
            return ctx['terminal']
        status=self._queue().status(job)
        state=status['state']
        response=dict(job=job,state=state,progress=status['progress'])
        if state in ('FAILED','CANCELLED'):
            self._research_journal().append(dict(ctx['base'],status=state.lower(),timestamp=datetime.now(timezone.utc).isoformat()))
            ctx['terminal']=response
        elif state=='COMPLETED':
            raw,info=self._sealed_capsule(ctx['base']['vault'])
            receipt=status['result']
            validate_receipt(receipt,raw,info['capsule_sha256'],ctx['options'])
            output=dict(run_id=ctx['base']['run_id'],receipt=receipt,
                        advice=advise(receipt['payload']['result']))
            sha=_hash(output)
            journal=self._research_journal()
            # Retain the same anchor if a local storage write must be retried.
            if 'anchor' not in ctx:
                ctx['anchor']=journal.append(dict(ctx['base'],status='completed',result_digest=sha,timestamp=datetime.now(timezone.utc).isoformat()))
            journal.verify_completion(ctx['anchor'],output['run_id'],sha)
            proof=dict(options=ctx['options'],output=output,sha256=sha,journal_anchor=ctx['anchor'])
            artifact=self._save_cv('sealed_research_result',ctx['base']['vault'],proof)
            response.update(artifact=artifact,**proof,profile=status['profile'])
            ctx['terminal']=response
        return response

    def _research_adjust(self,vault,artifacts,method='holm',alpha=.05):
        from xtrust.domain.research_routing import adjust_verified_family
        if type(artifacts) is not list or not 2<=len(artifacts)<=100 or len(set(artifacts))!=len(artifacts):
            raise ValueError('Select 2–100 distinct verified results')
        self._sealed_capsule(vault)
        runs=[]
        for artifact in artifacts:
            rec=self._read_cv('sealed_research_result',artifact)
            if rec['parent']!=vault: raise PermissionError('Mixed research vaults prohibited')
            r=self._research_read(artifact)
            runs.append({k:r[k] for k in ('output','sha256','journal_anchor')})
        derived=adjust_verified_family(self._research_journal(),runs,method=method,alpha=alpha)
        record=dict(format='sealed_research_adjustment',project=self.project,revision=self.revision,
                    vault=vault,sources=artifacts,proof=derived)
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE');self.projects._expect(db,self.project,self.revision)
            key=self.store.put_in_transaction(db,canonical_json(record),[vault,self.revision,*artifacts])
            self._register_scoped(db,'sealed_research_adjustment',key)
        return dict(artifact=key,**derived)

    def _research_adjust_read(self,artifact):
        from xtrust.domain.research_planner import _hash
        rec=self._read_scoped(artifact,'sealed_research_adjustment')
        if set(rec)!={'format','project','revision','vault','sources','proof'} or rec['format']!='sealed_research_adjustment' or (rec['project'],rec['revision'])!=(self.project,self.revision):
            raise ValueError('Adjustment scope')
        with closing(self.store.connect()) as db,db:
            if self.store.parents(db,artifact)!=sorted(set([rec['vault'],self.revision,*rec['sources']])):
                raise ValueError('Adjustment lineage')
        proof=rec['proof'];payload=proof['payload']
        if _hash(payload)!=proof['sha256'] or payload['scope']!='DERIVED_EXPLORATORY_RESULTS' or payload['authorization'] is not False:
            raise ValueError('Adjustment integrity')
        runs=[]
        for key in rec['sources']:
            if self._read_cv('sealed_research_result',key)['parent']!=rec['vault']:
                raise PermissionError('Foreign adjustment input')
            runs.append(self._research_read(key))
        if payload['source_digests']!=[r['sha256'] for r in runs]:
            raise ValueError('Adjustment source binding')
        self._research_journal().verify_record(proof['journal_anchor'],dict(status='derived_completed',
           result_digest=proof['sha256'],source_digests=payload['source_digests']))
        return dict(artifact=artifact,**proof)

    def _research_read(self,artifact):
        from xtrust.domain.research_studio import validate_receipt
        from xtrust.domain.research_planner import _hash
        rec=self._read_cv('sealed_research_result',artifact)
        proof=rec['proof']
        if set(proof)!={'options','output','sha256','journal_anchor'} or _hash(proof['output'])!=proof['sha256']:
            raise ValueError('Research artifact integrity')
        raw,info=self._sealed_capsule(rec['parent'])
        validate_receipt(proof['output']['receipt'],raw,info['capsule_sha256'],proof['options'])
        self._research_journal().verify_completion(proof['journal_anchor'],proof['output']['run_id'],proof['sha256'])
        return dict(artifact=artifact,**proof)

    def _cv_draft(self,vault,**args):
        from xtrust.domain.cv_preregistration import draft_protocol
        raw,info=self._sealed_capsule(vault)
        proof=draft_protocol(raw,info['capsule_sha256'],**args)
        key=self._save_cv('sealed_protocol',vault,proof)
        return {'protocol':key,**proof}

    def _save_cv(self,kind,parent,payload):
        record={'format':kind,'project':self.project,'revision':self.revision,
                'parent':parent,'proof':payload}
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE');self.projects._expect(db,self.project,self.revision)
            key=self.store.put_in_transaction(db,canonical_json(record),(parent,self.revision))
            self._register_scoped(db,kind,key)
        return key

    def _read_cv(self,kind,key):
        rec=self._read_scoped(key,kind)
        if set(rec)!={'format','project','revision','parent','proof'} or rec['format']!=kind or (rec['project'],rec['revision'])!=(self.project,self.revision):
            raise PermissionError('CV artifact scope')
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN')
            if self.store.parents(db,key)!=sorted({rec['parent'],self.revision}):
                raise PermissionError('CV artifact lineage')
        return rec

    def _cv_request(self,protocol,models):
        rec=self._read_cv('sealed_protocol',protocol)
        raw,info=self._sealed_capsule(rec['parent'])
        return raw,info['capsule_sha256'],{'protocol':rec['proof'],'models':models}

    def _cv_register(self,protocol,models,primary_metric):
        from xtrust.domain.capsule_cv import verify_request
        from xtrust.domain.preprocessing import pipeline_id
        raw,sha,options=self._cv_request(protocol,models)
        _,_,plan,_=verify_request(raw,sha,options)
        if primary_metric not in plan['metrics'] or 'dummy' not in models or len(models)<2:
            raise ValueError('Primary metric and dummy comparator required')
        proof={'protocol_sha256':options['protocol']['sha256'],'capsule_sha256':sha,
               'models':models,'primary_metric':primary_metric,'g03':'DRAFT_NOT_APPROVED',
               'pipeline':pipeline_id(plan),'production_access':'BLOCKED'}
        key=self._save_cv('sealed_cv_registration',protocol,proof)
        return {'registration':key,**proof}

    def _registered_request(self,registration):
        from xtrust.domain.capsule_cv import verify_request
        from xtrust.domain.preprocessing import pipeline_id
        rec=self._read_cv('sealed_cv_registration',registration)
        proof=rec['proof']
        if set(proof)!={'protocol_sha256','capsule_sha256','models','primary_metric','g03','pipeline','production_access'}:
            raise ValueError('Registration shape')
        raw,sha,options=self._cv_request(rec['parent'],proof['models'])
        _,_,plan,_=verify_request(raw,sha,options)
        if proof['protocol_sha256']!=options['protocol']['sha256'] or proof['capsule_sha256']!=sha or proof['primary_metric'] not in plan['metrics'] or 'dummy' not in proof['models'] or len(proof['models'])<2 or proof['g03']!='DRAFT_NOT_APPROVED' or proof['pipeline']!=pipeline_id(plan) or proof['production_access']!='BLOCKED':
            raise PermissionError('Registration binding')
        return rec,raw,sha,options

    def _cv_run_registered(self,registration):
        rec,raw,sha,options=self._registered_request(registration)
        job=self._queue()._submit(raw,sha,'__cv_internal__',[],options)
        self._cv_jobs[job]=(rec['parent'],list(options['models']),registration)
        while len(self._cv_jobs)>32:self._cv_jobs.pop(next(iter(self._cv_jobs)))
        return {'job':job,'registration':registration,'g03':'DRAFT_NOT_APPROVED'}

    def _cv_submit(self,protocol,models):
        raw,sha,options=self._cv_request(protocol,models)
        job=self._queue()._submit(raw,sha,'__cv_internal__',[],options)
        self._cv_jobs[job]=(protocol,list(models),None)
        while len(self._cv_jobs)>32:self._cv_jobs.pop(next(iter(self._cv_jobs)))
        return {'job':job,'protocol':protocol,'scope':'INNER_CV_INTERNAL_ONLY','g03':'DRAFT_NOT_APPROVED'}

    def _cv_collect(self,job):
        from xtrust.domain.capsule_cv import validate_receipt
        if job not in self._cv_jobs:raise PermissionError('Unknown scoped CV job')
        protocol,models,registration=self._cv_jobs[job]
        result=self._queue().status(job)
        if result['state']!='COMPLETED' or result['result'] is None:
            raise ValueError('Completed CV result required')
        raw,sha,options=self._cv_request(protocol,models)
        validate_receipt(result['result'],raw,sha,options)
        if registration is not None:
            rec,_,_,registered=self._registered_request(registration)
            if rec['parent']!=protocol or canonical_json(registered)!=canonical_json(options):raise PermissionError('Registration changed')
            key=self._save_cv('sealed_cv_registered_result',registration,{'result':result['result']})
            return {'artifact':key,'registration':registration,**result['result']}
        key=self._save_cv('sealed_cv_result',protocol,{'models':models,'result':result['result']})
        return {'artifact':key,**result['result']}

    def _cv_read(self,artifact):
        from xtrust.domain.capsule_cv import validate_receipt
        rec=self._read_cv('sealed_cv_result',artifact)
        proof=rec['proof']
        raw,sha,options=self._cv_request(rec['parent'],proof['models'])
        validate_receipt(proof['result'],raw,sha,options)
        return {'artifact':artifact,**proof['result']}

    def _cv_registered_report(self,artifact):
        from xtrust.domain.capsule_cv import validate_receipt,advise
        rec=self._read_cv('sealed_cv_registered_result',artifact)
        reg,raw,sha,options=self._registered_request(rec['parent'])
        receipt=rec['proof']['result']
        validate_receipt(receipt,raw,sha,options)
        advice=advise(receipt,raw,sha,options)
        payload={'format':'xtrust.cv.registered.report.v1','registration':rec['parent'],
                 'result_artifact':artifact,'receipt_sha256':receipt['sha256'],
                 'primary_metric':reg['proof']['primary_metric'],'models':reg['proof']['models'],
                 'scores':receipt['payload']['scores'],'advisor':advice,
                 'g03':'DRAFT_NOT_APPROVED','g04_g07':'LOCKED','production_access':'BLOCKED'}
        return {'payload':payload,'sha256':digest(canonical_json(payload))}

    def _vault_audit(self,vault):
        from xtrust.domain.vault_package import verify_vault
        self._scope()
        if not valid_hash(vault):raise ValueError('Invalid vault identity')
        try: obj=self._read_scoped(vault,'vault')
        except PermissionError:return self._sealed_capsule(vault)[1]
        if set(obj)!={'format','project','revision','binding','capsule','encrypted'} or obj['format']!='xtrust.project.vault.v1' or (obj['project'],obj['revision'])!=(self.project,self.revision):
            raise PermissionError('Foreign vault')
        self._resolve_binding(obj['binding'])
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN')
            if self.store.parents(db,vault)!=sorted({obj['binding'],obj['capsule'],obj['encrypted'],self.revision}) or any(self.store.parents(db,obj[k])!=[obj['binding']] for k in ('capsule','encrypted')):
                raise PermissionError('Vault lineage mismatch')
        capsule=self.store.read(obj['capsule']);raw=self.store.read(obj['encrypted'])
        expected,sha=self._capsule(obj['binding'])
        if capsule!=expected or digest(capsule)!=sha:raise PermissionError('Vault capsule binding mismatch')
        return {'vault':vault,**verify_vault(raw,digest(raw),capsule)}

    def _image_import(self,path,sha256):
        from xtrust.infrastructure.sandbox_launcher import _bounded_read
        from xtrust.domain.science_expansion import inspect_image
        if not valid_hash(sha256):raise ValueError('Expected digest required')
        raw=_bounded_read(Path(path),8_000_000)
        profile=inspect_image(raw,sha256)
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            self.projects._expect(db,self.project,self.revision)
            artifact=self.store.put_in_transaction(db,raw)
            record={'format':'xtrust.project.image.v1','project':self.project,'revision':self.revision,'artifact':artifact,'sha256':sha256}
            key=self.store.put_in_transaction(db,canonical_json(record),(artifact,self.revision))
            self._register_scoped(db,'image',key)
        return {'image':key,'profile':profile}

    def _image_verify(self,image):
        from xtrust.domain.science_expansion import inspect_image
        if not valid_hash(image):raise ValueError('Invalid image identity')
        obj=self._read_scoped(image,'image')
        if set(obj)!={'format','project','revision','artifact','sha256'} or obj['format']!='xtrust.project.image.v1' or (obj['project'],obj['revision'])!=(self.project,self.revision):
            raise PermissionError('Foreign image')
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN')
            if self.store.parents(db,image)!=sorted({obj['artifact'],self.revision}):raise PermissionError('Image lineage mismatch')
        return {'image':image,'profile':inspect_image(self.store.read(obj['artifact']),obj['sha256'])}

    def _scope(self):
        return self.attachments.list_keys(self.project,self.revision)

    def _data(self,key):
        if not valid_hash(key) or key not in self._scope():
            raise PermissionError('Dataset not attached to current project revision')
        return self.registry.read(key)

    def _attach(self,data,parent=None):
        key=self.registry.put(data,parent=parent)
        self.attachments._attach(self.project,self.revision,key)
        return key

    def prepare(self,dataset,kinds,problem,method,**options):
        from xtrust.domain.dataset_contract import bind_contract
        from xtrust.domain.split_generation import generate_split
        data=self._data(dataset)
        validate_typed_schema(data,kinds)
        c=bind_contract(data,kinds)
        if not c.features or not c.targets or len(c.group_columns)>1 or len(c.time_columns)>1:
            raise ValueError('Explicit features/targets and at most one group/time column required')
        if method not in ('random','group','temporal'):
            raise ValueError('Legacy G02 integration supports random, group, temporal only')
        p=generate_split(data,kinds,method=method,**options)
        raw=canonical_json({'columns':data.columns,'rows':data.rows}); snap=Snapshot(raw)
        ids=snap.row_ids
        if len(ids)!=len(set(ids)): raise PermissionError('Resolve duplicates before G02')
        contract={'dataset':snap.identity,'columns':list(data.columns),
                  'features':list(c.features),'targets':list(c.targets),'problem':problem,
                  'id_columns':list(c.id_columns),'sensitive_columns':list(c.sensitive_columns),
                  'schema_kinds':[k.value for k in kinds]}
        if c.group_columns: contract['group_column']=c.group_columns[0]
        if c.time_columns: contract['time_column']=c.time_columns[0]
        contract_raw=canonical_json(contract)
        split={'dataset':snap.identity,'contract':digest(contract_raw),'rows':ids,
               'train':[ids[i] for i in p.train],'validation':[ids[i] for i in p.validation],
               'test':[ids[i] for i in p.test],'calibration':[],
               'method':'chronological' if method=='temporal' else method}
        if method in ('group','temporal'):
            col=data.columns.index((c.group_columns if method=='group' else c.time_columns)[0])
            split['groups' if method=='group' else 'timestamps']=dict(zip(ids,[r[col] for r in data.rows]))
        split_raw=canonical_json(split)
        if not snap.verify_split(split_raw,contract_raw): raise ValueError('Legacy G01/G02 evidence rejected')
        root=self.store.put(raw,(dataset,))
        svc=_BranchAnalysisCore(self.store,root)
        first=svc.advance(svc.start(),Gate.DATA_CONTRACT,self.store.put(contract_raw,(root,)))
        branch=svc.advance(first,Gate.SPLIT_PLAN,self.store.put(split_raw,(root,)))
        # Content-addressed project/revision binding and exact schema; no user-supplied branch IDs.
        record={'format':'xtrust.workbench.binding.v1','project':self.project,'revision':self.revision,
                'dataset':dataset,'root':root,'branch':branch,'kinds':[k.value for k in kinds]}
        with closing(self.store.connect()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            self.projects._expect(db,self.project,self.revision)
            key=self.store.put_in_transaction(db,canonical_json(record),(dataset,root,self.revision))
            self._register_scoped(db,'binding',key)
        return {'binding':key,'dataset':dataset,'train_rows':len(p.train),'validation_rows':len(p.validation),
                'test_rows':len(p.test),'g01_g02':'INTERNAL_VERIFIED','production_access':'BLOCKED'}

    def _resolve_binding(self,binding):
        if not valid_hash(binding): raise ValueError('Invalid binding')
        # Validate project metadata first; never use a stale revision.
        self._scope()
        obj=self._read_scoped(binding,'binding')
        if type(obj) is not dict or set(obj)!={'format','project','revision','dataset','root','branch','kinds'} or obj['format']!='xtrust.workbench.binding.v1' or (obj['project'],obj['revision'])!=(self.project,self.revision):
            raise PermissionError('Foreign or invalid analysis binding')
        data=self._data(obj['dataset'])
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN')
            if self.store.parents(db,binding)!=sorted({obj['dataset'],obj['root'],self.revision}) or self.store.parents(db,obj['root'])!=[obj['dataset']]:
                raise PermissionError('Binding artifact lineage mismatch')
        raw=canonical_json({'columns':data.columns,'rows':data.rows})
        if self.store.read(obj['root'])!=raw:
            raise PermissionError('Binding snapshot mismatch')
        # Revalidate the original role mapping against the branch; no role spoofing.
        svc=_BranchAnalysisCore(self.store,obj['root'])
        root,tip=svc._bound_snapshot(obj['branch'])
        rs=svc._workflow.controller.load(root,tip)
        if len(rs)!=2: raise PermissionError('Verified G01/G02 required')
        c=json.loads(self.store.read(rs[0].evidence))
        for role, names in [(Role.FEATURE,c['features']),(Role.TARGET,c['targets']),
                            (Role.ID,c.get('id_columns',[])),(Role.SENSITIVE,c.get('sensitive_columns',[])),
                            (Role.GROUP,[c['group_column']] if 'group_column' in c else []),
                            (Role.TIME,[c['time_column']] if 'time_column' in c else [])]:
            if set(names)!={n for n,r in zip(data.columns,data.roles) if r is role}:
                raise PermissionError('Binding role mismatch')
        if c.get('schema_kinds')!=obj['kinds']: raise PermissionError('G01 schema binding mismatch')
        kinds=tuple(Kind(k) for k in obj['kinds'])
        validate_typed_schema(data,kinds)
        return svc,obj['branch'],kinds

    def analyze(self,binding,method,columns,options=None):
        svc,branch,kinds=self._resolve_binding(binding)
        r=svc.parameterized_analysis(branch,kinds,method=method,columns=columns,options=options)
        r['payload']['project_binding']=binding
        r['sha256']=digest(canonical_json(r['payload']))
        return r

    def execute(self,tab,action,raw):
        from xtrust.domain.engine_inventory import ALL_METHODS
        from xtrust.domain.hub_operations import data_card,compare_versions,privacy_assessment,redact_columns,check_constraints
        from xtrust.domain.split_generation import generate_split
        from xtrust.domain.dataset import Dataset
        from xtrust.domain.schema import convert_schema
        from xtrust.application.data_hub import summarize
        a=parse_request(tab,action,raw)
        self._scope()
        from xtrust.domain.workbench_catalog import SEALED_HUB_VIEWS
        if action in SEALED_HUB_VIEWS.values(): return self._sealed_hub_view(action, **a)
        if action=='sealed_protocol_draft':return self._cv_draft(**a)
        if action=='sealed_cv_register':return self._cv_register(**a)
        if action=='sealed_cv_run_registered':return self._cv_run_registered(**a)
        if action=='sealed_selection_record':return self._sealed_selection_record(**a)
        if action=='sealed_lock_draft':return self._sealed_lock_draft(**a)
        if action=='sealed_approve_prefix':return self._sealed_approve_prefix(**a)
        if action=='sealed_final_evaluate':return self._sealed_final_from_file(**a)
        if action=='sealed_archive':return self._sealed_archive(**a)
        if action=='sealed_lock_review':return self._sealed_lock_review(**a)
        if action=='sealed_candidate_review':return self._sealed_candidate_review(**a)
        if action=='sealed_gate_review':return self._sealed_gate_review(**a)
        if action=='sealed_cv_registered_report':return self._cv_registered_report(**a)
        if action=='sealed_cv_submit':return self._cv_submit(**a)
        if action=='sealed_cv_collect':return self._cv_collect(**a)
        if action=='sealed_cv_read':return self._cv_read(**a)
        if action=='sealed_cv_advice':
            from xtrust.domain.capsule_cv import advise
            rec=self._read_cv('sealed_cv_result',a['artifact'])
            raw,sha,options=self._cv_request(rec['parent'],rec['proof']['models'])
            return advise(rec['proof']['result'],raw,sha,options)
        if action in ('queue_submit','queue_sealed') and a.get('method') in ('__cv_internal__','__research_internal__'):
            raise PermissionError('Private operation requires a scoped sealed request')
        if action=='protocol_draft':
            from xtrust.domain.cv_preregistration import draft_protocol
            binding=a.pop('binding');capsule,sha=self._capsule(binding)
            proof=draft_protocol(capsule,sha,**a)
            with closing(self.store.connect()) as db,db:
                db.execute('BEGIN IMMEDIATE');self.projects._expect(db,self.project,self.revision)
                key=self.store.put_in_transaction(db,canonical_json(proof),(binding,self.revision))
                self._register_scoped(db,'protocol_draft',key)
            return {'protocol':key,**proof}
        if action=='import_sealed_csv':return self._import_sealed_csv(**a)
        if action=='queue_sealed':
            capsule,info=self._sealed_capsule(a.pop('vault'))
            # Integrity is checked; this is still a plan-only internal computation, not verified G01/G02.
            sha=info['capsule_sha256']
            return {'job':self._queue()._submit(capsule,sha,**a),'capsule_sha256':sha,'g01_g02':'PLAN_ONLY'}
        if action=='seal_vault':return self._seal_vault(**a)
        if action=='vault_audit':return self._vault_audit(**a)
        if action=='image_import':return self._image_import(**a)
        if action=='image_verify':return self._image_verify(**a)
        if action=='proxy_association':
            from xtrust.domain.science_expansion import proxy_association
            binding=a.pop('binding');data,kinds,plan,records=self._verified(binding)
            result=proxy_association(data,kinds,plan,**a)
            result.update({'project_binding':binding,'verified_g01':records[0].identity,'verified_g02':records[1].identity})
            return {'payload':result,'sha256':digest(canonical_json(result))}
        if action=='queue_submit':
            capsule,sha=self._capsule(a.pop('binding'))
            return {'job':self._queue()._submit(capsule,sha,**a),'capsule_sha256':sha}
        if action in ('queue_status','queue_cancel') and a['job'] in self._research_jobs:
            raise PermissionError('Use scoped research collection')
        if action=='queue_status':return self._queue().status(a['job'])
        if action=='queue_cancel':return {'cancel_requested':self._queue().cancel(a['job'])}
        if action=='queue_events':return self._queue().events(a.get('cursor',0))
        if action=='advisor_health':
            from xtrust.domain.data_intelligence import MODULES_V22
            return {'tabs':sum(len(m.tabs) for m in MODULES_V22),'routed_tabs':sum(bool(actions(t)) for m in MODULES_V22 for t in m.tabs),
                    'datasets':len(self._scope()),'production_access':'BLOCKED','operational_tabs':0,
                    'g03_g07':'LOCKED','isolation':'NOT QUALIFIED','auto_execute':False}
        if action.startswith('sealed_') and action[7:] in ALL_METHODS:
            capsule,info=self._sealed_capsule(a['vault'])
            sha=info['capsule_sha256']
            return {'job':self._queue()._submit(capsule,sha,action[7:],a['columns'],a.get('options')),
                    'capsule_sha256':sha,'g01_g02':'PLAN_ONLY'}
        if action in ALL_METHODS:
            return self.analyze(a['binding'],action,a['columns'],a.get('options'))
        if action.startswith('import_'):
            # Only after public policy authorization. No URL or connector credential handling.
            with Path(a.pop('path')).open('rb') as f: payload=f.read(16_000_001)
            if len(payload)>16_000_000: raise ValueError('Import budget')
            if action=='import_object':
                from xtrust.domain.connector_payloads import checked_object
                payload=checked_object(payload,expected_sha256=a.pop('sha256'))
            if action=='import_sqlite':
                from xtrust.domain.connector_payloads import decode_sqlite
                data=decode_sqlite(payload,a['table'])
            elif action=='import_jsonl':
                from xtrust.domain.connector_payloads import decode_jsonl
                data=decode_jsonl(payload,tuple(a['columns']))
            else:
                fmt=a.pop('format')
                if fmt=='csv':
                    from xtrust.domain.csv_contract import decode_csv
                    data=decode_csv(payload,**a)
                elif fmt=='xlsx':
                    from xtrust.infrastructure.xlsx_contract import decode_xlsx
                    data=decode_xlsx(payload,**a)
                elif fmt=='parquet':
                    from xtrust.infrastructure.parquet_contract import decode_parquet
                    data=decode_parquet(payload,**a)
                else: raise ValueError('Unsupported import format')
            return {'dataset':self._attach(data),'rows':len(data.rows),'columns':list(data.columns)}
        if action=='search_attached':
            from xtrust.domain.hub_lineage import search_cards
            cards=[]
            for key in self._scope():
                d=self._data(key)
                cards.append({'id':key,'name':' '.join(d.columns),'tags':[]})
            return search_cards(cards,a['query'],limit=a.get('limit',50))
        key=a.pop('dataset');data=self._data(key)
        if action=='reference_move':
            from xtrust.infrastructure.dataset_history import DatasetHistory
            name=a['name']
            if type(name) is not str or not name.strip() or len(name)>64: raise ValueError('Invalid reference name')
            scoped=digest(canonical_json([self.project,self.revision,name]))
            h=DatasetHistory(self.store)
            # Previous event can only move the exact namespaced reference.
            return h.move(scoped,key,expected_event=a.get('expected_event'))
        if action in ('upstream','downstream','lineage_audit'):
            from xtrust.domain.hub_lineage import trace_lineage
            allowed=set(self._scope())
            with closing(self.store.connect()) as db, db:
                db.execute('BEGIN')
                # No global traversal; only direct edges with both ends attached.
                edges=[]
                for child in sorted(allowed):
                    for parent in self.store.parents(db,child):
                        if parent in allowed:
                            edges.append((parent,child))
                            if len(edges)>10000: raise ValueError('Lineage budget')
            if action=='lineage_audit':
                return {'upstream':trace_lineage(edges,key,direction='upstream'),
                        'downstream':trace_lineage(edges,key,direction='downstream')}
            return trace_lineage(edges,key,direction=action)

        if 'kinds' in a: a['kinds']=tuple(Kind(k) for k in a['kinds'])
        if action=='prepare_analysis': return self.prepare(key,**a)
        if action=='constraints': return check_constraints(data,a['schema'])
        if action=='revise':
            revised=Dataset(data.columns,data.rows,tuple(Role(r) for r in a['roles']))
            if 'kinds' in a: revised=convert_schema(revised,a['kinds'])
            return {'dataset':self._attach(revised,key)}
        if action=='compare': return compare_versions(data,self._data(a['other']))
        if action=='snapshot': return {'dataset':key,'version':data.version_hash,'rows':len(data.rows)}
        if action.startswith('split'):
            if action!='split': a['method']='group' if action=='split_group' else 'temporal'
            # Return planning counts and identity, not row positions for holdout.
            p=generate_split(data,**a)
            return {'split_hash':p.split_hash,'method':p.method,'train_rows':len(p.train),
                    'validation_rows':len(p.validation),'test_rows':len(p.test),'trusted':False}
        if action=='privacy': return privacy_assessment(data)
        if action=='mask': return {'dataset':self._attach(redact_columns(data,a['columns']),key)}
        if action=='card': return data_card(data,**a)
        if action=='quality': return summarize(data)
        raise ValueError('Unsupported action')

class ProjectWorkbench:
    def __init__(self, *, trusted_local=False):
        self._core=None
        self.trusted_local = trusted_local is True

    def close(self):
        if self._core is not None:
            self._core.close();self._core=None

    def _local_core(self, projects, project, revision):
        from .execution_policy import authorize_local_route
        authorize_local_route('Local & File Upload', 'import_sealed_csv', trusted_local=self.trusted_local)
        if self._core is None or (self._core.projects,self._core.project,self._core.revision)!=(projects,project,revision):
            self.close()
            self._core = _ProjectWorkbenchCore(projects,project,revision)
        return self._core

    def list_sealed(self, projects, project, revision):
        """List scoped identifiers, without opening any capsule or holdout."""
        core = self._local_core(projects,project,revision)
        with closing(core.store.connect()) as db, db:
            db.execute('BEGIN')
            projects._expect(db,project,revision)
            return [row[0] for row in db.execute(
                "SELECT artifact FROM workbench_artifacts WHERE project=? AND revision=? AND kind='sealed_vault' ORDER BY artifact LIMIT 200",
                (project,revision))]

    def research_submit(self,projects,project,revision,vault,options):
        # Same explicit trusted-local policy as existing train-only worker.
        core=self._local_core(projects,project,revision)
        return core._research_submit(vault,options)

    def research_status(self,projects,project,revision,job):
        return self._local_core(projects,project,revision)._research_status(job)

    def research_cancel(self,projects,project,revision,job):
        core=self._local_core(projects,project,revision)
        if job not in core._research_jobs:
            raise PermissionError('Unknown scoped research job')
        return {'cancel_requested':core._queue().cancel(job)}

    def research_read(self,projects,project,revision,artifact):
        core=self._local_core(projects,project,revision)
        try:
            return core._research_read(artifact)
        except PermissionError:
            return core._research_adjust_read(artifact)

    def research_adjust(self,projects,project,revision,vault,artifacts,method,alpha):
        return self._local_core(projects,project,revision)._research_adjust(vault,artifacts,method,alpha)

    def research_history(self,projects,project,revision,vault):
        core=self._local_core(projects,project,revision)
        core._sealed_capsule(vault)
        with closing(core.store.connect()) as db,db:
            projects._expect(db,project,revision)
            return [r[0] for r in db.execute(
                "SELECT w.artifact FROM workbench_artifacts w JOIN edges e ON e.child=w.artifact "
                "WHERE w.project=? AND w.revision=? AND w.kind='sealed_research_result' AND e.parent=? "
                "ORDER BY w.rowid DESC LIMIT 100",(project,revision,vault))]

    def preprocessing_audit(self, projects, project, revision, vault):
        from xtrust.domain.preprocessing import audit
        core = self._local_core(projects,project,revision)
        raw, info = core._sealed_capsule(vault)
        return {**audit(raw,info['capsule_sha256']), 'vault':vault,
                'validation_rows':info['validation_rows'], 'test_rows':info['test_rows'],
                'custodians':info['custodians']}

    def preprocessing_preview(self, projects, project, revision, vault, feature, policy):
        from xtrust.domain.preprocessing import preview_feature
        core = self._local_core(projects,project,revision)
        raw, info = core._sealed_capsule(vault)
        return preview_feature(raw,info['capsule_sha256'],feature,policy)

    def preprocessing_draft(self, projects, project, revision, vault, *, problem, method, folds, metrics, seed, gap, preprocessing=None):
        from xtrust.domain.cv_preregistration import draft_protocol
        from xtrust.domain.preprocessing import preview_protocol
        from xtrust.domain.capsule_cv import MODELS
        core = self._local_core(projects,project,revision)
        raw, info = core._sealed_capsule(vault)
        receipt = draft_protocol(raw,info['capsule_sha256'], problem=problem,method=method,folds=folds,metrics=metrics,seed=seed,gap=gap,preprocessing=preprocessing)
        preview = preview_protocol(raw,info['capsule_sha256'],receipt,list(MODELS[problem]))
        # Persist only after full validation; use exactly the existing scientific draft format.
        protocol = core._save_cv('sealed_protocol',vault,receipt)
        return {**preview,'protocol':protocol,'sha256':receipt['sha256'],'problem':problem,
                'method':method,'metrics':list(metrics)}

    def protected_final(self, projects, project, revision, approval, key_path, password, confirm):
        from .execution_policy import authorize_local_route
        authorize_local_route('Artifact & Run Binding','sealed_final_evaluate',trusted_local=self.trusted_local)
        if confirm is not True:
            raise ValueError('Explicit final evaluation confirmation required')
        core = self._local_core(projects,project,revision)
        core._read_cv('sealed_prefix_approval',approval)
        from .custodian_keys import load_custodian_private
        if not Path(key_path).is_absolute():
            raise ValueError('Absolute key path required')
        key = load_custodian_private(key_path,password)
        return core._sealed_final_evaluate(approval,key,confirm)

    def train_preview(self, projects, project, revision, vault):
        from .execution_policy import authorize_local_route
        from .guided_import import train_preview
        authorize_local_route('Local & File Upload', 'import_sealed_csv', trusted_local=self.trusted_local)
        core = _ProjectWorkbenchCore(projects, project, revision)
        try:
            raw, info = core._sealed_capsule(vault)
            return train_preview(raw, info['capsule_sha256'])
        finally:
            core.close()

    def execute(self,projects,project,revision,tab,action,raw):
        # Only the static health diagnostic is public. It must not construct
        # a workbench, open a project store, or inspect dataset contents.
        if tab == 'Smart Advisor Health Checks' and action == 'advisor_health':
            parse_request(tab, action, raw)
            ExecutionPolicy().authorize(Operation.DIAGNOSTIC)
            from xtrust.domain.data_intelligence import MODULES_V22
            from xtrust.domain.workbench_catalog import tab_status
            inventory=[{'tab':t, 'routes':[{'action':r['action'], 'execution_status':r['execution_status']} for r in tab_status(t, trusted_local=self.trusted_local)['routes']]} for m in MODULES_V22 for t in m.tabs]
            return {'route_inventory':inventory, 'tabs':sum(len(m.tabs) for m in MODULES_V22),
                    'routed_tabs':sum(bool(actions(t)) for m in MODULES_V22 for t in m.tabs),
                    'datasets':None,'production_access':'BLOCKED','operational_tabs':0,
                    'diagnostic_routes':1,
                    'blocked_routes':sum(r['execution_status']=='BLOCKED' for t in inventory for r in t['routes']),
                    'trusted_local_routes':sum(r['execution_status']=='TRUSTED_LOCAL_AVAILABLE' for t in inventory for r in t['routes']),
                    'g03_g07':'LOCKED','isolation':'NOT QUALIFIED','auto_execute':False}
        from .execution_policy import authorize_local_route
        authorize_local_route(tab, action, trusted_local=self.trusted_local)
        args = parse_request(tab, action, raw)
        if self._core is None or (self._core.projects,self._core.project,self._core.revision)!=(projects,project,revision):
            self.close()
            self._core=_ProjectWorkbenchCore(projects,project,revision)
        if action == 'sealed_cv_advice':
            return self._core._cv_registered_report(args['artifact'])['payload']['advisor']
        if action == "vault_audit":
            return self._core._sealed_capsule(args["vault"])[1]
        return self._core.execute(tab,action,raw)
