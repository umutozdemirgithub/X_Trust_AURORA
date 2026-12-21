"""Structural evidence contracts only; never grant scientific gate approval."""
import json
from xtrust.domain.gates import Gate, valid_hash

REFERENCES = {
    Gate.PROTOCOL: ('split', 'pipeline', 'fold_plan', 'metrics', 'leakage_audit'),
    Gate.CHAMPION: ('protocol', 'candidate', 'run', 'hyperparameters', 'rationale'),
    Gate.FINAL_LOCK: ('champion', 'model', 'calibration_policy', 'threshold_policy', 'trust_plan', 'test_metrics'),
    Gate.FINAL_EVALUATION: ('final_lock', 'test_scope', 'consumption_receipt', 'results'),
    Gate.ARCHIVE: ('evaluation', 'manifest', 'results', 'report', 'integrity_report'),
}

def validate_contract(gate: Gate, payload: bytes, predecessor: str, read) -> bool:
    """Check exact schema, predecessor binding and referenced artifact existence.

    A successful result is structural only, not proof of scientific validity.
    """
    if not isinstance(gate, Gate) or gate not in REFERENCES or not valid_hash(predecessor):
        return False
    try:
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('Duplicate key')
                result[key] = value
            return result
        obj = json.loads(payload, object_pairs_hook=unique)
        fields = REFERENCES[gate]
        if not isinstance(obj, dict) or set(obj) != set(fields):
            return False
        if obj[fields[0]] != predecessor:
            return False
        for key in fields:
            if not valid_hash(obj[key]) or not isinstance(read(obj[key]), bytes):
                return False
        return True
    except (ValueError, KeyError, TypeError, OSError):
        return False
