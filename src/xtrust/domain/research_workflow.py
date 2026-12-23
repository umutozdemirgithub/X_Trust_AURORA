"""Audited exploratory workflow. No holdout access or confirmatory authorization."""
import uuid
from datetime import datetime, timezone
from .research_capsule import run_training_analysis, CONTRACTS
from .research_planner import METHODS, _hash


def capability_inventory():
    return tuple(dict(method=name, training_binding=name in CONTRACTS,
                      confirmatory=False, os_isolation_verified=False)
                 for name in sorted(METHODS))


def advise(result):
    """Evidence-linked suggestions, never automatic mutations or test selection."""
    suggestions = []
    if 'p_value' in result and isinstance(result['p_value'], (int,float)):
        suggestions.append(dict(code='INFERENCE_CONTEXT', evidence=result['p_value'],
            message='Interpret with effect size, uncertainty, design and multiplicity; do not select tests by significance.'))
    for limitation in result.get('limitations', []):
        suggestions.append(dict(code='METHOD_LIMITATION', message=str(limitation)))
    return suggestions


def execute(journal, raw, expected, plan, bindings):
    run_id = str(uuid.uuid4())
    base = dict(run_id=run_id, plan_digest=plan.digest, capsule_digest=expected,
                scope='TRAIN_CAPSULE_INTERNAL')
    def record(status, **extra):
        return journal.append(dict(base,status=status,timestamp=datetime.now(timezone.utc).isoformat(),**extra))
    record('started')
    try:
        receipt = run_training_analysis(raw, expected, plan, bindings)
        if _hash(receipt['payload']) != receipt['sha256']:
            raise ValueError('Result integrity failure')
        output = dict(run_id=run_id, receipt=receipt, advice=advise(receipt['payload']['result']))
        digest = _hash(output)
    except Exception as exc:
        record('failed',error_type=type(exc).__name__)
        raise
    anchor = record('completed',result_digest=digest)
    return dict(output=output,sha256=digest,journal_anchor=anchor)
