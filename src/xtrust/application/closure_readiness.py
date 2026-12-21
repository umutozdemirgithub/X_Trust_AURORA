"""Conservative release readiness from explicit independently reviewed criteria.

This is reporting only, never an authorization capability.
"""
from dataclasses import dataclass
from .isolation_qualification import assess

@dataclass(frozen=True)
class Readiness:
    missing_tabs: tuple
    missing_gates: tuple
    isolation_status: str
    blockers: tuple
    scientific_access: str = 'BLOCKED'


def readiness(*, expected_tabs, tested_tabs, gate_prefix, isolation_observations,
              independent_isolation_verified=False):
    if type(expected_tabs) not in (tuple,list) or len(expected_tabs)!=72 or any(type(t) is not str or not t.strip() for t in expected_tabs) or len(set(expected_tabs))!=72:
        raise ValueError('Expected 72 distinct tab identities')
    if type(tested_tabs) is not dict or any(k not in expected_tabs or type(v) is not bool for k,v in tested_tabs.items()):
        raise ValueError('Invalid functional evidence')
    if type(gate_prefix) is not int or not 0<=gate_prefix<=7 or type(independent_isolation_verified) is not bool:
        raise ValueError('Invalid review inputs')
    q=assess(isolation_observations)
    tabs=tuple(t for t in expected_tabs if tested_tabs.get(t) is not True)
    gates=tuple(range(gate_prefix+1,8))
    blockers=[]
    if tabs: blockers.append('FUNCTIONAL_TAB_ACCEPTANCE')
    if gates: blockers.append('GATE_CHAIN')
    if q.missing or q.failed or not independent_isolation_verified: blockers.append('INDEPENDENT_OS_ISOLATION')
    # A caller-provided flag is not an attestation; production policy remains closed.
    blockers.append('PRODUCTION_AUTHORIZATION_NOT_IMPLEMENTED')
    return Readiness(tabs,gates,q.status,tuple(blockers))
