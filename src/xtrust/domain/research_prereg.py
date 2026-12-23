"""Immutable local preregistration receipts; never grants holdout access."""
import json
import math
from datetime import datetime, timezone
from .research_planner import _hash, METHODS


def freeze(journal, plan, bindings, *, alpha, minimum_n, statement):
    payload = json.loads(plan.manifest)
    if _hash(payload) != plan.digest or payload['mode'] != 'confirmatory' or payload['method'] not in METHODS:
        raise ValueError('Valid confirmatory plan required')
    if isinstance(alpha, bool) or not isinstance(alpha, (int,float)) or not math.isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError('Invalid alpha')
    if type(minimum_n) is not int or minimum_n < 2:
        raise ValueError('Invalid minimum sample size')
    if not isinstance(statement,str) or not statement.strip() or not isinstance(bindings,dict) or not bindings:
        raise ValueError('Hypothesis and bindings required')
    record = dict(status='preregistered', plan_digest=plan.digest, bindings_digest=_hash(bindings),
                  statement_digest=_hash(statement), alpha=alpha, minimum_n=minimum_n,
                  timestamp=datetime.now(timezone.utc).isoformat(), authorization=False)
    anchor = journal.append(record)
    return dict(record=record, anchor=anchor)


def verify(journal, receipt, plan, bindings, n):
    record = receipt['record']
    if record['status'] != 'preregistered' or record['plan_digest'] != plan.digest or record['bindings_digest'] != _hash(bindings):
        raise ValueError('Preregistration deviation')
    if type(n) is not int or n < record['minimum_n']:
        raise ValueError('Insufficient sample size')
    journal.verify_record(receipt['anchor'], record)
    return dict(preregistration_verified=True, authorization=False)
