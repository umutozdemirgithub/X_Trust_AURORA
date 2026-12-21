"""Conservative release readiness from explicit independently reviewed criteria.

This is reporting only, never an authorization capability.
"""
from dataclasses import dataclass
from .isolation_qualification import assess, Probe

DEFERRED_PROBES = tuple(p.value for p in (Probe.TOKEN_RESTRICTED, Probe.NETWORK_DENIED, Probe.CHILD_ESCAPE_DENIED, Probe.CANCEL_CLEANUP))

@dataclass(frozen=True)
class Readiness:
    missing_tabs: tuple
    missing_gates: tuple
    isolation_status: str
    blockers: tuple
    scientific_access: str = 'BLOCKED'
    deferred_probes: tuple = ()


def readiness(*, expected_tabs, tested_tabs, gate_prefix, isolation_observations,
              independent_isolation_verified=False, defer_advanced_isolation=False):
    if type(expected_tabs) not in (tuple,list) or len(expected_tabs)!=72 or any(type(t) is not str or not t.strip() for t in expected_tabs) or len(set(expected_tabs))!=72:
        raise ValueError('Expected 72 distinct tab identities')
    if type(tested_tabs) is not dict or any(k not in expected_tabs or type(v) is not bool for k,v in tested_tabs.items()):
        raise ValueError('Invalid functional evidence')
    if type(gate_prefix) is not int or not 0<=gate_prefix<=7 or type(independent_isolation_verified) is not bool:
        raise ValueError('Invalid review inputs')
    if type(defer_advanced_isolation) is not bool:
        raise ValueError('Invalid deferral flag')
    q=assess(isolation_observations)
    tabs=tuple(t for t in expected_tabs if tested_tabs.get(t) is not True)
    gates=tuple(range(gate_prefix+1,8))
    blockers=[]
    if tabs: blockers.append('FUNCTIONAL_TAB_ACCEPTANCE')
    if gates: blockers.append('GATE_CHAIN')
    deferred = DEFERRED_PROBES if defer_advanced_isolation else ()
    if any(p not in deferred for p in q.missing + q.failed) or (not defer_advanced_isolation and not independent_isolation_verified):
        blockers.append('INDEPENDENT_OS_ISOLATION')
    if any(p in deferred for p in q.failed):
        blockers.append('OBSERVED_ADVANCED_ISOLATION_FAILURE')
    # A caller-provided flag is not an attestation; production policy remains closed.
    blockers.append('PRODUCTION_AUTHORIZATION_NOT_IMPLEMENTED')
    return Readiness(tabs,gates,q.status,tuple(blockers), deferred_probes=deferred)
