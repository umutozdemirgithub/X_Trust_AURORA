"""Bounded exploratory analysis of existing training capsules, not authorization."""
import inspect
import json
import math
from .train_capsule import decode_capsule
from .research_planner import METHODS, _hash
from .dataset import Role
from .schema import Kind

# Explicit input contracts: parameters cannot replace projected observations.
CONTRACTS = {
    'descriptive_profile': ('values',), 'bootstrap_mean': ('values',),
    'regression_influence': ('rows','target'),
    'ridge_regression': ('rows','target'), 'weibull_lifetime': ('values',),
    'exploratory_factor_analysis': ('rows',), 'cluster_profile': ('rows',),
    'instrumental_variables': ('rows','target','instruments'),
    'principal_components': ('rows',), 'factorability': ('rows',), 'association': ('x','y'), 'normality_screen': ('values',),
    'linear_regression': ('rows','target'), 'generalized_linear_model': ('rows','target'),
    'quantile_regression': ('rows','target'), 'variance_inflation': ('rows',),
    'paired_inference': ('first','second'), 'paired_snr': ('reference','observed'),
    'spectral_profile': ('values',), 'coherence_profile': ('first','second'),
    'time_frequency_profile': ('values',), 'haar_decomposition': ('values',),
    'individuals_moving_range': ('values',), 'process_capability': ('values',),
    'cronbach_alpha': ('values',), 'binary_item_analysis': ('values',),
    'bland_altman': ('values',), 'kaplan_meier': ('durations','events'),
}
MATRIX = {('regression_influence','rows'), ('ridge_regression','rows'), ('exploratory_factor_analysis','rows'), ('cluster_profile','rows'), ('instrumental_variables','rows'), ('instrumental_variables','instruments'), ('principal_components','rows'), ('factorability','rows'),('linear_regression','rows'), ('generalized_linear_model','rows'),
          ('quantile_regression','rows'), ('variance_inflation','rows'),
          ('cronbach_alpha','values'), ('binary_item_analysis','values'), ('bland_altman','values')}
ORDERED = {'spectral_profile','coherence_profile','time_frequency_profile','haar_decomposition','individuals_moving_range'}

def run_training_analysis(raw, expected, plan_record, bindings):
    data, kinds, meta = decode_capsule(raw, expected)
    payload = json.loads(plan_record.manifest)
    if _hash(payload) != plan_record.digest or payload['snapshot'] != expected:
        raise ValueError('Plan/capsule binding failure')
    if payload['mode'] != 'exploratory':
        raise PermissionError('Confirmatory execution not authorized')
    method = payload['method']
    if method not in CONTRACTS or set(bindings) != set(CONTRACTS[method]):
        raise ValueError('Unsupported training input contract')
    params = payload['parameters']
    if method in {'two_sample_inference','rank_comparison','permutation_mean','fixed_effect_meta','random_effects_meta'}:
        raise PermissionError('Independent sample/study design contract not implemented')
    if set(params) & set(bindings):
        raise ValueError('Observation override prohibited')
    if method in ORDERED and (meta.get('split_method') not in ('temporal','rolling') or not meta.get('ordered_train')):
        raise PermissionError('Ordered temporal training required; sampling regularity must be independently verified')
    args = {}
    for name, column in bindings.items():
        matrix = (method,name) in MATRIX
        cols = column if matrix else [column]
        if not isinstance(cols,list) or not cols or len(cols)>64 or any(not isinstance(c,str) for c in cols) or len(set(cols))!=len(cols):
            raise ValueError('Invalid column binding')
        indices = [data.columns.index(c) for c in cols]
        for idx in indices:
            if data.roles[idx] not in (Role.FEATURE, Role.TARGET):
                raise PermissionError('Scientific column required')
            if kinds[idx] not in (Kind.INTEGER,Kind.FLOAT,Kind.BOOLEAN):
                raise ValueError('Numeric schema required')
            if name in ('rows','instruments') and data.roles[idx] is not Role.FEATURE:
                raise PermissionError('Predictor must be a feature')
            if name=='target' and data.roles[idx] is not Role.TARGET:
                raise PermissionError('Target role required')
        if any(row[idx] is None for row in data.rows for idx in indices):
            raise ValueError('Missing observations require explicit handling')
        values = [[float(row[idx]) for idx in indices] for row in data.rows]
        if not all(math.isfinite(v) for row in values for v in row):
            raise ValueError('Nonfinite observations')
        args[name] = values if matrix else [row[0] for row in values]
    fn = METHODS[method]
    inspect.signature(fn).bind(**args, **params)
    result = fn(**args, **params)
    receipt = dict(scope='TRAIN_CAPSULE_INTERNAL', capsule_sha256=expected,
                   dataset_hash=meta['dataset_hash'], split_hash=meta['split_hash'],
                   plan_digest=plan_record.digest, bindings=dict(bindings), result=result,
                   authorization=False, os_isolation_verified=False)
    return dict(payload=receipt, sha256=_hash(receipt))
