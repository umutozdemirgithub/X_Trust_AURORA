"""Explicit functional acceptance inventory; never grants execution rights."""
from xtrust.domain.data_intelligence import MODULES_V22
from xtrust.domain.workbench_catalog import actions
from .closure_readiness import readiness


def inventory():
    return tuple((m.workspace, m.title, tab, tuple(a['action'] for a in actions(tab)))
                 for m in MODULES_V22 for tab in m.tabs)


def review(action_results, *, gate_prefix=0, isolation_observations=None):
    """Require each declared action, not just navigation, to be reviewed.

    Results are observations supplied by a reviewer, not trusted attestations.
    """
    rows = inventory()
    expected = {(tab, action) for _, _, tab, routes in rows for action in routes}
    if type(action_results) is not dict or any(k not in expected or type(v) is not bool for k,v in action_results.items()):
        raise ValueError('Invalid action evidence')
    matrix = []
    for workspace, module, tab, routes in rows:
        missing = tuple(a for a in routes if (tab,a) not in action_results)
        failed = tuple(a for a in routes if action_results.get((tab,a)) is False)
        matrix.append(dict(workspace=workspace,module=module,tab=tab,actions=routes,
                           missing=missing,failed=failed,passed=bool(routes) and not missing and not failed))
    status = readiness(expected_tabs=tuple(r['tab'] for r in matrix),
                       tested_tabs={r['tab']:r['passed'] for r in matrix},gate_prefix=gate_prefix,
                       isolation_observations={} if isolation_observations is None else isolation_observations)
    return matrix,status
