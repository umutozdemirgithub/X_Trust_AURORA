"""Strict data-minimizing worker request. No OS or authenticity claim."""
import json
from .artifacts import canonical_json,digest
from .dataset import Dataset,Role
from .dataset_contract import bind_contract,require_train_only
from .gates import valid_hash
from .schema import Kind,validate_typed_schema

def _unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj: raise ValueError('Duplicate capsule field')
        obj[k]=v
    return obj

def create_capsule(data,kinds,plan):
    validate_typed_schema(data,kinds)
    contract=bind_contract(data,kinds)
    rows=require_train_only(data,plan,contract,plan.train)
    allowed=tuple(i for i,r in enumerate(data.roles) if r in (Role.FEATURE,Role.TARGET,Role.TIME))
    # IDs and private metadata must not hide duplicate scientific observations.
    groups=[{digest(canonical_json(tuple(data.rows[i][j] for j in allowed))) for i in part}
            for part in (plan.train,plan.validation,plan.test)]
    if groups[0]&groups[1] or groups[0]&groups[2] or groups[1]&groups[2]:
        raise PermissionError('Duplicate observations cross split boundaries')
    projected=Dataset(tuple(data.columns[i] for i in allowed),tuple(tuple(r[i] for i in allowed) for r in rows),tuple(data.roles[i] for i in allowed))
    payload={'format':'xtrust.train.capsule.v1','dataset_hash':data.version_hash,
             'contract_hash':contract.contract_hash,'split_hash':plan.split_hash,
             'split_method':plan.method,'ordered_train':tuple(sorted(plan.train))==plan.train,
             'columns':projected.columns,'roles':[r.value for r in projected.roles],
             'kinds':[kinds[i].value for i in allowed],'rows':projected.rows,
             'projection_hash':projected.version_hash}
    raw=canonical_json(payload)
    if len(raw)>16_000_000: raise ValueError('Capsule budget')
    return raw,digest(raw)

def decode_capsule(raw,expected):
    if type(raw) is not bytes or not 0<len(raw)<=16_000_000 or not valid_hash(expected) or digest(raw)!=expected:
        raise ValueError('Capsule integrity/budget')
    obj=json.loads(raw,object_pairs_hook=_unique)
    if type(obj) is not dict or set(obj)!={'format','dataset_hash','contract_hash','split_hash','split_method','ordered_train','columns','roles','kinds','rows','projection_hash'} or obj['format']!='xtrust.train.capsule.v1' or canonical_json(obj)!=raw:
        raise ValueError('Invalid capsule format')
    if not all(valid_hash(obj[k]) for k in ('dataset_hash','contract_hash','split_hash','projection_hash')) or obj['split_method'] not in ('random','group','stratified','temporal','rolling') or type(obj['ordered_train']) is not bool:
        raise ValueError('Invalid capsule provenance')
    if any(type(obj[k]) is not list for k in ('columns','roles','kinds','rows')) or any(type(row) is not list for row in obj['rows']):
        raise ValueError('Invalid capsule shape')
    data=Dataset(tuple(obj['columns']),tuple(tuple(r) for r in obj['rows']),tuple(Role(r) for r in obj['roles']))
    if not data.rows or any(r not in (Role.FEATURE,Role.TARGET,Role.TIME) for r in data.roles) or data.version_hash!=obj['projection_hash']:
        raise PermissionError('Invalid training projection')
    kinds=tuple(Kind(k) for k in obj['kinds'])
    validate_typed_schema(data,kinds)
    return data,kinds,obj

def analyze_capsule(raw,expected,*,method,columns,options=None):
    from .train_engine import _analyze_rows
    data,kinds,obj=decode_capsule(raw,expected)
    result=_analyze_rows(data,kinds,data.rows,method=method,columns=columns,options=options,
                         dataset_hash=obj['dataset_hash'],contract_hash=obj['contract_hash'],
                         split_hash=obj['split_hash'],split_method=obj['split_method'],ordered_train=obj['ordered_train'])
    result['payload']['capsule_sha256']=expected
    result['payload']['scope']='TRAIN_CAPSULE_INTERNAL'
    result['sha256']=digest(canonical_json(result['payload']))
    return result
