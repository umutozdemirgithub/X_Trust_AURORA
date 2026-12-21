"""Structural validators. Actual dataset provenance must be checked by the data service."""
import json
from xtrust.domain.gates import valid_hash

def _names(value):
    return isinstance(value,list) and all(isinstance(x,str) and bool(x.strip()) for x in value) and len(set(value)) == len(value)

def data_contract(payload: bytes) -> bool:
    try:
        d = json.loads(payload)
        columns, targets, features = (d[k] for k in ("columns","targets","features"))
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
