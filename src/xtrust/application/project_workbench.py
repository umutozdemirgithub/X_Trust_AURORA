"""Project/revision-bound orchestration. Public service denies before IO.

Internal core exists for deterministic contract tests; do not expose it to Qt.
Current persistence is not an OS boundary and saves a legacy full snapshot,
therefore production access must remain disabled.
"""
import json
from pathlib import Path
from contextlib import closing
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
        key=self.store.put(canonical_json(record),(dataset,root,self.revision))
        return {'binding':key,'dataset':dataset,'train_rows':len(p.train),'validation_rows':len(p.validation),
                'test_rows':len(p.test),'g01_g02':'INTERNAL_VERIFIED','production_access':'BLOCKED'}

    def analyze(self,binding,method,columns,options=None):
        if not valid_hash(binding): raise ValueError('Invalid binding')
        # Validate project metadata first; never use a stale revision.
        self._scope()
        obj=json.loads(self.store.read(binding))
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
        r=svc.parameterized_analysis(obj['branch'],kinds,method=method,columns=columns,options=options)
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
    def execute(self,projects,project,revision,tab,action,raw):
        ExecutionPolicy().authorize(Operation.SCIENTIFIC)
        return _ProjectWorkbenchCore(projects,project,revision).execute(tab,action,raw)
