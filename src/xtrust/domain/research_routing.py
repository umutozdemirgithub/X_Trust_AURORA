"""Explicit source routing; no protected-data or confirmatory authorization."""
import inspect
from .research_capsule import CONTRACTS
from .research_planner import METHODS, V3A_MODULES, _hash

DESIGN = frozenset({'independent_t_power','independent_t_sample_size'}).union(
    *(getattr(m, 'DESIGN_METHODS', ()) for m in V3A_MODULES))
DERIVED = frozenset({'adjust_pvalues','residual_autocorrelation'}).union(
    *(getattr(m, 'DERIVED_METHODS', ()) for m in V3A_MODULES))
DESIGN_REQUIRED = frozenset({'difference_in_differences'})

def inventory():
    routes = {}
    for name in sorted(METHODS):
        route = ('training' if name in CONTRACTS else 'design' if name in DESIGN else
                 'derived_results_required' if name in DERIVED else
                 'paired_design_required' if name in DESIGN_REQUIRED else 'unsupported')
        routes[name] = route
    return routes

def run_design(method, parameters):
    if method not in DESIGN or not isinstance(parameters,dict):
        raise ValueError('Only prospective design calculations permitted')
    fn = METHODS[method]
    inspect.signature(fn).bind(**parameters)
    payload = dict(method=method, parameters=parameters, result=fn(**parameters),
                   scope='PROSPECTIVE_DESIGN', authorization=False)
    return dict(payload=payload, sha256=_hash(payload))


def adjust_verified_family(journal, runs, *, method='holm', alpha=0.05):
    """Adjust scalar p-values from distinct audited exploratory runs on one capsule.

    The caller defines the hypothesis family; completeness is not inferred.
    """
    if not isinstance(runs, list) or not 2 <= len(runs) <= 10000:
        raise ValueError('Expected 2–10000 audited runs')
    ids, plans, values, snapshots = [], [], [], set()
    for run in runs:
        output = run['output']
        if _hash(output) != run['sha256']:
            raise ValueError('Run integrity failure')
        receipt = output['receipt']; payload = receipt['payload']
        if _hash(payload) != receipt['sha256'] or payload['scope'] != 'TRAIN_CAPSULE_INTERNAL':
            raise ValueError('Invalid training receipt')
        journal.verify_completion(run['journal_anchor'], output['run_id'], run['sha256'])
        ids.append(output['run_id']); plans.append(_hash([payload['plan_digest'],payload['bindings']]))
        snapshots.add(payload['capsule_sha256'])
        p = payload['result'].get('p_value')
        if type(p) not in (int,float):
            raise ValueError('Scalar p-value required')
        values.append(p)
    if len(set(ids)) != len(ids) or len(set(plans)) != len(plans) or len(snapshots) != 1:
        raise ValueError('Distinct hypotheses on one capsule required')
    payload = dict(scope='DERIVED_EXPLORATORY_RESULTS', run_ids=ids, source_digests=[r['sha256'] for r in runs],
                   result=METHODS['adjust_pvalues'](values,method=method,alpha=alpha), authorization=False,
                   limitations=['Caller-defined family; completeness and hypothesis independence not established'])
    digest = _hash(payload)
    anchor = journal.append(dict(status='derived_completed', result_digest=digest, source_digests=payload['source_digests']))
    return dict(payload=payload,sha256=digest,journal_anchor=anchor)
