"""Bounded exploratory analysis of existing training capsules, not authorization."""
import inspect
import json
import math
from .train_capsule import decode_capsule
from .research_planner import METHODS, _hash
from .dataset import Role
from .schema import Kind

# Explicit input contracts: parameters cannot replace projected observations.
GROUPED = {'two_sample_inference','rank_comparison','permutation_mean','rank_omnibus','one_way_anova','variance_diagnostics'}
TABLES = {'categorical_association','paired_binary_test'}
CONTRACTS = {
    **{m: ('outcome','group') for m in GROUPED},
    **{m: ('first','second') for m in TABLES},
    'beta_binomial_posterior': ('binary',),
    'fixed_effects_panel': ('rows','target','groups'),
    'nominal_krippendorff': ('ratings',),
    'fixed_effect_meta': ('effects','standard_errors'),
    'random_effects_meta': ('effects','standard_errors'),
    'combined_sum_uncertainty': ('estimates','standard_uncertainties'),

    'logrank_two_sample': ('durations','events','groups'),
    'cohen_kappa': ('first','second'),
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
MATRIX = {('fixed_effects_panel','rows'), ('nominal_krippendorff','ratings'), ('regression_influence','rows'), ('ridge_regression','rows'), ('exploratory_factor_analysis','rows'), ('cluster_profile','rows'), ('instrumental_variables','rows'), ('instrumental_variables','instruments'), ('principal_components','rows'), ('factorability','rows'),('linear_regression','rows'), ('generalized_linear_model','rows'),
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
    if set(params) & (set(bindings) | ({'first','second','groups'} if method in GROUPED else set()) | ({'table'} if method in TABLES else set())):
        raise ValueError('Observation override prohibited')
    if method in ORDERED and (meta.get('split_method') not in ('temporal','rolling') or not meta.get('ordered_train')):
        raise PermissionError('Ordered temporal training required; sampling regularity must be independently verified')
    if method in {'spectral_profile','coherence_profile','time_frequency_profile','haar_decomposition'}:
        from datetime import datetime
        time_indices = [i for i,r in enumerate(data.roles) if r is Role.TIME]
        if len(time_indices)!=1:
            raise ValueError('Exactly one timestamp column required for uniform sampling')
        i=time_indices[0]
        if kinds[i] is Kind.DATETIME:
            # Datetimes are accepted for already authorized capsule plans.
            times=[datetime.fromisoformat(row[i].replace('Z', '+00:00')) for row in data.rows]
            if any((t.tzinfo is None) != (times[0].tzinfo is None) for t in times):
                raise ValueError('Mixed timezone-aware and naive timestamps')
            steps=[(b-a).total_seconds() for a,b in zip(times,times[1:])]
        elif kinds[i] in (Kind.INTEGER, Kind.FLOAT):
            # Temporal and rolling split generation use numeric UTC timestamps.
            times=[float(row[i]) for row in data.rows]
            steps=[b-a for a,b in zip(times,times[1:])]
        else:
            raise ValueError('ISO datetime or numeric UTC sampling axis required')
        if (not steps or not math.isfinite(steps[0]) or steps[0]<=0 or
                any(not math.isfinite(v) or not math.isclose(v,steps[0],rel_tol=1e-8,abs_tol=1e-9) for v in steps)):
            raise ValueError('Nonuniform or nonmonotonic sampling axis')
        if method!='haar_decomposition' and not math.isclose(float(params.get('sampling_hz',0)),1/steps[0],rel_tol=1e-8):
            raise ValueError('Sampling frequency inconsistent with timestamps')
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
            categorical = (method in GROUPED and name=='group') or method in {'cohen_kappa','nominal_krippendorff','categorical_association'} or (method in {'logrank_two_sample','fixed_effects_panel'} and name=='groups')
            if kinds[idx] not in (Kind.INTEGER,Kind.FLOAT,Kind.BOOLEAN) and not (categorical and kinds[idx] in (Kind.TEXT,Kind.CATEGORY)):
                raise ValueError('Numeric schema required')
            if name in ('rows','instruments') and data.roles[idx] is not Role.FEATURE:
                raise PermissionError('Predictor must be a feature')
            if name=='target' and data.roles[idx] is not Role.TARGET:
                raise PermissionError('Target role required')
        if any(row[idx] is None for row in data.rows for idx in indices):
            raise ValueError('Missing observations require explicit handling')
        categorical = (method in GROUPED and name=='group') or method in {'cohen_kappa','nominal_krippendorff','categorical_association'} or (method=='logrank_two_sample' and name=='groups') or (method=='fixed_effects_panel' and name=='groups')
        values = [[row[idx] if categorical else float(row[idx]) for idx in indices] for row in data.rows]
        if not all(isinstance(v,str) or math.isfinite(v) for row in values for v in row):
            raise ValueError('Nonfinite observations')
        args[name] = values if matrix else [row[0] for row in values]
    if method == 'cohen_kappa':
        # Numeric category codes are preserved as labels, not interpreted as distances.
        args = {k: [str(v) for v in values] for k, values in args.items()}
    if method == 'logrank_two_sample':
        if len(set(bindings.values())) != 3:
            raise ValueError('Distinct duration, event and group columns required')
        labels = sorted(set(args['groups']))
        if len(labels) != 2:
            raise ValueError('Exactly two log-rank groups required')
        mapping = {label: code for code, label in enumerate(labels)}
        args['groups'] = [mapping[label] for label in args['groups']]
    if method in GROUPED:
        if bindings['outcome'] == bindings['group']:
            raise ValueError('Distinct outcome and group required')
        labels = sorted(set(args['group']))
        if not 2 <= len(labels) <= 64:
            raise ValueError('Expected 2–64 groups')
        samples = [[v for v,g in zip(args['outcome'],args['group']) if g==label] for label in labels]
        if method in {'two_sample_inference','rank_comparison','permutation_mean'}:
            if len(samples)!=2: raise ValueError('Exactly two groups required')
            args = dict(first=samples[0],second=samples[1])
        else:
            if method=='rank_omnibus' and params.get('method','kruskal')!='kruskal':
                raise ValueError('Repeated-measure design not supported by independent groups')
            args = dict(groups=samples)
    if method in TABLES:
        if bindings['first']==bindings['second']: raise ValueError('Distinct columns required')
        a,b=args['first'],args['second']
        x,y=sorted(set(a)),sorted(set(b))
        if method=='paired_binary_test':
            if not set(x+y)<= {0.,1.}: raise ValueError('Binary codes required')
            x=y=[0.,1.]
        if max(len(x),len(y))>64: raise ValueError('Category limit exceeded')
        xi={v:i for i,v in enumerate(x)}; yi={v:i for i,v in enumerate(y)}
        table=[[0]*len(y) for _ in x]
        for v,w in zip(a,b): table[xi[v]][yi[w]]+=1
        args=dict(table=table)
    if method=='nominal_krippendorff':
        args['ratings']=[[str(v) for v in row] for row in args['ratings']]
    if method in {'fixed_effect_meta','random_effects_meta','combined_sum_uncertainty'}:
        if len(set(bindings.values()))!=2: raise ValueError('Distinct estimate and uncertainty columns required')
    if method == 'beta_binomial_posterior':
        if set(params) & {'successes','trials'}: raise ValueError('Observation override prohibited')
        binary = args['binary']
        if not set(binary) <= {0.,1.}: raise ValueError('Binary observations required')
        args = dict(successes=int(sum(binary)), trials=len(binary))
    fn = METHODS[method]
    inspect.signature(fn).bind(**args, **params)
    result = fn(**args, **params)
    receipt = dict(scope='TRAIN_CAPSULE_INTERNAL', capsule_sha256=expected,
                   dataset_hash=meta['dataset_hash'], split_hash=meta['split_hash'],
                   plan_digest=plan_record.digest, bindings=dict(bindings), result=result,
                   authorization=False, os_isolation_verified=False)
    return dict(payload=receipt, sha256=_hash(receipt))
