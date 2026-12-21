"""Pure schema and row validation; no production access authorization."""
import math
from datetime import date, datetime

_TYPES = {'integer': int, 'float': float, 'boolean': bool, 'string': str, 'date': date, 'datetime': datetime}

def validate_rows(rows, schema):
    if not isinstance(schema, dict) or not schema:
        raise ValueError('Nonempty schema required')
    for name, spec in schema.items():
        if not isinstance(name, str) or not name or not isinstance(spec, dict) or spec.get('type') not in _TYPES:
            raise ValueError('Invalid field specification')
        if set(spec) - {'type','nullable','min','max','allowed','unique'}:
            raise ValueError('Unknown constraint')
        if 'min' in spec and 'max' in spec and spec['min'] > spec['max']:
            raise ValueError('Invalid bounds')
    errors = []
    seen = {k:set() for k,s in schema.items() if s.get('unique')}
    for i,row in enumerate(rows):
        if not isinstance(row,dict) or set(row)!=set(schema):
            errors.append((i,'*','keys')); continue
        for k,s in schema.items():
            v=row[k]
            if v is None:
                if not s.get('nullable'): errors.append((i,k,'null'))
                continue
            if type(v) is not _TYPES[s['type']]:
                errors.append((i,k,'type')); continue
            if type(v) is float and not math.isfinite(v):
                errors.append((i,k,'nonfinite')); continue
            if 'min' in s and v<s['min']: errors.append((i,k,'min'))
            if 'max' in s and v>s['max']: errors.append((i,k,'max'))
            if 'allowed' in s and v not in s['allowed']: errors.append((i,k,'allowed'))
            if k in seen:
                if v in seen[k]: errors.append((i,k,'duplicate'))
                seen[k].add(v)
    return {'valid':not errors,'errors':errors}
