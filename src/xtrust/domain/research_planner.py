"""Pure research planning contract. Not a vault authorization or isolation boundary."""
import hashlib
import importlib
import json
from dataclasses import dataclass
from types import MappingProxyType
from . import (research_advanced, research_multivariate, research_models, research_diagnostics, research_additional, research_agreement, research_design, research_extended, research_inference,
               research_multiplicity, research_quality, research_reliability, research_signal, research_survival)

V3A_MODULE_NAMES = ('research_v3a_profiling', 'research_v3a_inference', 'research_v3a_association',
                    'research_v3a_design', 'research_v3a_regression', 'research_v3a_mixed',
                    'research_v3a_multivariate', 'research_v3a_timeseries', 'research_v3a_causal',
                    'research_v3a_psychometrics', 'research_v3a_biomedical', 'research_v3a_engineering',
                    'research_v3a_bayes', 'research_v3a_extended_models')
_LEGACY_MODULES = (research_advanced, research_multivariate, research_models, research_diagnostics, research_additional, research_agreement, research_design, research_extended, research_inference,
                   research_multiplicity, research_quality, research_reliability, research_signal, research_survival)
V3A_MODULES = tuple(importlib.import_module(f'{__package__}.{n}') for n in V3A_MODULE_NAMES)
_MODULES = _LEGACY_MODULES + V3A_MODULES


def _collect():
    methods = {}
    for m in _MODULES:
        for n, f in vars(m).items():
            if n.startswith('_') or not callable(f) or getattr(f, '__module__', None) != m.__name__:
                continue
            if n in methods:
                raise RuntimeError(f'Duplicate scientific method name: {n}')
            methods[n] = f
    return methods


METHODS = MappingProxyType(_collect())

def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)

def _hash(value):
    return hashlib.sha256(_canonical(value).encode()).hexdigest()

@dataclass(frozen=True)
class ResearchPlan:
    manifest: str
    digest: str


def plan(method, snapshot, parameters, *, mode='exploratory', hypothesis=None):
    if method not in METHODS: raise ValueError('Unsupported method')
    if not isinstance(snapshot,str) or len(snapshot)!=64 or any(c not in '0123456789abcdef' for c in snapshot): raise ValueError('Invalid snapshot hash')
    if mode not in ('exploratory','confirmatory'): raise ValueError('Invalid inference mode')
    if mode=='confirmatory' and (not isinstance(hypothesis,str) or not hypothesis.strip()): raise ValueError('Hypothesis required')
    if not isinstance(parameters,dict): raise ValueError('Parameters must be an object')
    payload=dict(version=1,method=method,snapshot=snapshot,parameters=parameters,mode=mode,hypothesis=hypothesis)
    return ResearchPlan(_canonical(payload),_hash(payload))


def run_fixture(plan_record, inputs):
    """Run explicit synthetic fixtures only; no protected dataset access."""
    import inspect
    payload=json.loads(plan_record.manifest)
    if _hash(payload)!=plan_record.digest: raise ValueError('Plan integrity failure')
    if payload['mode']!='exploratory': raise ValueError('Confirmatory execution requires preregistration service')
    fn=METHODS[payload['method']]
    if not isinstance(inputs,dict) or set(inputs)&set(payload['parameters']): raise ValueError('Invalid or overlapping inputs')
    args={**inputs,**payload['parameters']}
    inspect.signature(fn).bind(**args)
    input_hash=_hash(inputs)
    result=fn(**args)
    return dict(plan_digest=plan_record.digest,input_digest=input_hash,method=payload['method'],scope='SYNTHETIC_FIXTURE_ONLY',result=result,authorization=False)
