"""Structural validators. Actual dataset provenance must be checked by the data service."""
import json
from xtrust.domain.gates import valid_hash

def _names(value):
    return isinstance(value,list) and all(isinstance(x,str) and bool(x.strip()) for x in value) and len(set(value)) == len(value)

def data_contract(payload: bytes) -> bool:
    try:
        d = json.loads(payload)
        columns, targets, features = (d[k] for k in ("columns","targets","features"))
        groups = [features,targets]
        for name in ('group_column','time_column'):
            if name in d:
                if not isinstance(d[name],str) or not d[name].strip(): return False
                groups.append([d[name]])
        for name in ('sensitive_columns','id_columns'):
            if name in d:
                if not _names(d[name]): return False
                groups.append(d[name])
        bound=[name for group in groups for name in group]
        if len(bound)!=len(set(bound)) or not set(bound)<=set(columns): return False
        if 'schema_kinds' in d:
            from xtrust.domain.schema import Kind
            values=d['schema_kinds']
            if type(values) is not list or len(values)!=len(columns) or any(v not in [k.value for k in Kind] for v in values):
                return False
        return (valid_hash(d["dataset"]) and all(_names(x) for x in (columns,targets,features))
                and bool(targets) and bool(features) and not set(targets)&set(features)
                and set(targets+features)<=set(columns)
                and d["problem"] in ("regression","classification","forecasting","multioutput","multilabel"))
    except (ValueError, TypeError, KeyError, UnicodeError):
        return False

def split_plan(payload: bytes) -> bool:
    try:
        d = json.loads(payload)
        if not valid_hash(d["dataset"]) or not valid_hash(d["contract"]):
            return False
        universe = d["rows"]
        parts = [d[k] for k in ("train","validation","calibration","test")]
        if not _names(universe) or not all(_names(p) for p in parts) or not parts[0] or not parts[1] or not parts[3]:
            return False
        flat = [x for p in parts for x in p]
        if len(flat)!=len(set(flat)) or set(flat)!=set(universe):
            return False
        method = d["method"]
        if method == "group":
            groups = d["groups"]
            if set(groups)!=set(universe) or not all(isinstance(g,str) and g for g in groups.values()):
                return False
            seen = set()
            for p in parts:
                current = {groups[x] for x in p}
                if seen & current:
                    return False
                seen |= current
        elif method == "chronological":
            times = d["timestamps"]
            if set(times)!=set(universe) or not all(type(t) is int for t in times.values()):
                return False
            last = None
            for p in parts:
                if p:
                    values = [times[x] for x in p]
                    if last is not None and min(values)<=last:
                        return False
                    last = max(values)
        elif method != "random":
            return False
        return True
    except (ValueError, TypeError, KeyError, UnicodeError, AttributeError):
        return False
