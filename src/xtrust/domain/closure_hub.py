"""Fixed synthetic Data Hub demonstrations; no file or production IO."""
from .artifacts import canonical_json, digest

METHODS = ('Snapshot hash', 'Snapshot diff', 'Feature dictionary', 'Synthetic data card', 'Strict schema check', 'Schema delta', 'Audit hash chain')

def snapshot(rows):
    return digest(canonical_json(rows))

def snapshot_diff(before, after):
    if len(before) != len(after):
        raise ValueError('Aligned rows required')
    return {'changed_rows': [i for i,(a,b) in enumerate(zip(before,after)) if canonical_json(a)!=canonical_json(b)],
            'before_hash': snapshot(before), 'after_hash': snapshot(after)}

def synthetic_hub(method):
    rows = [{'feature': 1, 'target': 0}, {'feature': 2, 'target': 1}]
    if method == 'Snapshot hash': result = {'sha256': snapshot(rows)}
    elif method == 'Snapshot diff': result = snapshot_diff(rows, [rows[0], {'feature': 3, 'target': 1}])
    elif method == 'Feature dictionary': result = {'feature': {'type': 'integer', 'role': 'feature'}, 'target': {'type': 'integer', 'role': 'target'}}
    elif method == 'Synthetic data card': result = {'rows': len(rows), 'columns': 2, 'source': 'fixed synthetic fixture', 'sha256': snapshot(rows)}
    elif method == 'Strict schema check': result = validate_integer_schema(rows, {'feature':'integer','target':'integer'})
    elif method == 'Schema delta': result = schema_delta({'feature':'integer'}, {'feature':'float','target':'integer'})
    elif method == 'Audit hash chain': result = audit_chain([{'action':'synthetic ingest'}, {'action':'synthetic validation'}])
    else: raise ValueError('Unknown synthetic hub method')
    return {'method': method, 'result': str(result), 'note': 'Synthetic demonstration only; not a persisted artifact or production authorization'}


def validate_integer_schema(rows, schema):
    """Exact keys and integer types; bool is not an integer for this contract."""
    if not isinstance(schema, dict) or not schema or any(v != 'integer' for v in schema.values()):
        raise ValueError('Unsupported schema')
    errors = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != set(schema):
            errors.append((i, 'keys'))
        else:
            errors.extend((i, k) for k in schema if type(row[k]) is not int)
    return {'valid': not errors, 'errors': errors}


def schema_delta(before, after):
    return {'added': sorted(after.keys()-before.keys()), 'removed': sorted(before.keys()-after.keys()),
            'changed': sorted(k for k in before.keys() & after.keys() if before[k] != after[k]),
            'breaking': bool(before.keys()-after.keys() or any(before[k]!=after[k] for k in before.keys() & after.keys()))}


def audit_chain(events):
    previous = '0'*64
    chain = []
    for event in events:
        entry = {'previous': previous, 'event': event}
        previous = digest(canonical_json(entry))
        chain.append(dict(entry, sha256=previous))
    return chain
