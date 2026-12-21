"""Data Hub calculations on explicit in-memory snapshots, no connector authority."""
from collections import Counter
from .artifacts import canonical_json, digest
from .dataset import Dataset, Role
from .dataset_contract import bind_contract
from .closure_contracts import validate_rows
from .closure_governance import pii_flags, consent
from .closure_hub import schema_delta

def data_card(data, kinds, metadata):
    c=bind_contract(data,kinds)
    return {'version':data.version_hash,'contract':c.contract_hash,'rows':len(data.rows),
            'columns':[{'name':n,'kind':k.value,'role':r.value} for n,k,r in zip(data.columns,kinds,data.roles)],
            'quality':data.quality(),'consent_metadata':consent(metadata),
            'authorization':False}

def compare_versions(before, after):
    if type(before) is not Dataset or type(after) is not Dataset:
        raise ValueError('Dataset snapshots required')
    result={'before':before.version_hash,'after':after.version_hash,
            'schema':schema_delta(dict(zip(before.columns,[r.value for r in before.roles])),
                                  dict(zip(after.columns,[r.value for r in after.roles])))}
    if before.columns!=after.columns:
        result['row_comparison']='UNAVAILABLE_DIFFERENT_COLUMNS'
    else:
        a=Counter(digest(canonical_json(r)) for r in before.rows)
        b=Counter(digest(canonical_json(r)) for r in after.rows)
        result.update(added_rows=sum((b-a).values()),removed_rows=sum((a-b).values()),unchanged_rows=sum((a&b).values()))
    return result

def privacy_assessment(data):
    if type(data) is not Dataset: raise ValueError('Dataset required')
    return {'suspected_email_counts':pii_flags([dict(zip(data.columns,r)) for r in data.rows]),
            'sensitive_columns':[c for c,r in zip(data.columns,data.roles) if r is Role.SENSITIVE],
            'limitation':'Email pattern only; not PII clearance or anonymization assurance'}

def redact_columns(data, columns):
    if type(data) is not Dataset or not isinstance(columns,(list,tuple)) or not columns or not set(columns)<=set(data.columns):
        raise ValueError('Select existing columns')
    indices={data.columns.index(c) for c in columns}
    return Dataset(data.columns,tuple(tuple(None if i in indices else v for i,v in enumerate(row)) for row in data.rows),
                   tuple(Role.IGNORE if i in indices else role for i,role in enumerate(data.roles)))

def check_constraints(data, schema):
    if type(data) is not Dataset or set(schema)!=set(data.columns): raise ValueError('Complete schema required')
    return validate_rows([dict(zip(data.columns,r)) for r in data.rows],schema)
