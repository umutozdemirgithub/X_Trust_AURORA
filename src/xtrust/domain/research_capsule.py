"""Bounded exploratory analysis of existing training capsules, not authorization."""
import inspect
import json
import math
import warnings
from datetime import datetime, timezone
from .train_capsule import decode_capsule
from .research_planner import METHODS, _MODULES, _hash
from .research_errors import InputContractError, AuthorizationError, IntegrityError, NumericalError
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
# Methods whose observations must lie on a verified uniform time axis.
SAMPLED = {'spectral_profile','coherence_profile','time_frequency_profile','haar_decomposition'}
# Legacy categorical bindings keep their historical value conventions.
LEGACY_CATEGORICAL = lambda method, name: ((method in GROUPED and name=='group')
    or method in {'cohen_kappa','nominal_krippendorff','categorical_association'}
    or (method in {'logrank_two_sample','fixed_effects_panel'} and name=='groups'))
# Extension protocol: V3-A modules declare their own input contracts. Categorical
# bindings always reach the method as canonical string labels, never coerced numbers.
CATEGORICAL = set()
TARGET_BINDINGS = set()
for _m in _MODULES:
    for _k, _v in getattr(_m, 'CONTRACTS', {}).items():
        if _k in CONTRACTS:
            raise RuntimeError('Duplicate scientific input contract: ' + _k)
        CONTRACTS[_k] = tuple(_v)
    MATRIX |= set(getattr(_m, 'MATRIX', ()))
    CATEGORICAL |= set(getattr(_m, 'CATEGORICAL', ()))
    TARGET_BINDINGS |= set(getattr(_m, 'TARGET_BINDINGS', ()))
    ORDERED |= set(getattr(_m, 'ORDERED', ()))
    SAMPLED |= set(getattr(_m, 'SAMPLED', ()))
ORDERED |= SAMPLED
_UNITS = {'s':1.0,'ms':1e-3,'us':1e-6,'min':60.0,'h':3600.0,'d':86400.0}
CONTROL_PARAMETERS = frozenset({'time_axis_unit'})


def _label(value):
    """Canonical categorical label; numeric codes are labels, not magnitudes."""
    if isinstance(value, bool): return 'true' if value else 'false'
    if isinstance(value, int): return str(value)
    if isinstance(value, float): return repr(value)
    return str(value)


def _ordered_labels(values):
    labels = sorted(set(values))
    try:
        return sorted(labels, key=float)
    except ValueError:
        return labels


def _real(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputContractError(f'{name} must be a finite real number')
    return float(value)


def verify_time_axis(data, kinds, params, need_rate):
    """Return the verified uniform sampling interval in seconds.

    Numeric axes (required by temporal splits) need an explicit physical unit;
    ISO axes must be uniformly naive or uniformly timezone-aware.
    """
    indices = [i for i, r in enumerate(data.roles) if r is Role.TIME]
    if len(indices) != 1:
        raise InputContractError('Exactly one timestamp column required for uniform sampling')
    i = indices[0]
    column = [row[i] for row in data.rows]
    if any(v is None for v in column):
        raise InputContractError('Missing timestamps are not permitted on a sampling axis')
    if kinds[i] is Kind.DATETIME:
        if 'time_axis_unit' in params:
            raise InputContractError('time_axis_unit applies only to numeric time axes')
        try:
            parsed = [datetime.fromisoformat(v) for v in column]
        except (TypeError, ValueError) as exc:
            raise InputContractError('Invalid ISO timestamp on sampling axis') from exc
        if len({p.tzinfo is not None for p in parsed}) != 1:
            raise InputContractError('Mixed naive and timezone-aware timestamps')
        # Subtract timestamps before converting to floating seconds. Epoch-sized
        # floats lose sub-microsecond spacing and inflate absolute tolerances.
        parsed = [p.astimezone(timezone.utc) if p.tzinfo else p for p in parsed]
        steps = [(b-a).total_seconds() for a,b in zip(parsed, parsed[1:])]
    elif kinds[i] in (Kind.INTEGER, Kind.FLOAT):
        unit = params.get('time_axis_unit')
        if (need_rate or unit is not None) and (not isinstance(unit, str) or unit not in _UNITS):
            raise InputContractError('Numeric time axis requires time_axis_unit in ' + ','.join(sorted(_UNITS)))
        scale = _UNITS.get(unit, 1.0)
        if any(isinstance(v, bool) or not math.isfinite(v) for v in column):
            raise InputContractError('Nonfinite timestamps')
        steps = [(b-a) * scale for a,b in zip(column, column[1:])]
    else:
        raise InputContractError('Datetime or numeric sampling axis required')
    if not steps or any(not math.isfinite(v) or v <= 0 for v in steps):
        raise InputContractError('Nonuniform or nonmonotonic sampling axis')
    tolerance = 1e-8 * steps[0]
    if any(abs(v - steps[0]) > tolerance for v in steps):
        raise InputContractError('Nonuniform or nonmonotonic sampling axis')
    return steps[0]

def run_training_analysis(raw, expected, plan_record, bindings):
    data, kinds, meta = decode_capsule(raw, expected)
    payload = json.loads(plan_record.manifest)
    if _hash(payload) != plan_record.digest or payload['snapshot'] != expected:
        raise IntegrityError('Plan/capsule binding failure')
    if payload['mode'] != 'exploratory':
        raise AuthorizationError('Confirmatory execution not authorized')
    method = payload['method']
    if method not in CONTRACTS or not isinstance(bindings, dict) or set(bindings) != set(CONTRACTS[method]):
        raise InputContractError('Unsupported training input contract')
    all_params = payload['parameters']
    params = {k: v for k, v in all_params.items() if k not in CONTROL_PARAMETERS}
    if set(all_params) & (set(bindings) | ({'first','second','groups'} if method in GROUPED else set()) | ({'table'} if method in TABLES else set())):
        raise InputContractError('Observation override prohibited')
    function = METHODS[method]
    parameters = inspect.signature(function).parameters
    # Every scientific column may be bound at most once per analysis.
    flat = [c for column in bindings.values() for c in (column if isinstance(column, list) else [column])]
    if len(set(map(str, flat))) != len(flat):
        raise InputContractError('Distinct columns required for every binding')
    if method in ORDERED and (meta.get('split_method') not in ('temporal','rolling') or not meta.get('ordered_train')):
        raise AuthorizationError('Ordered temporal training required; sampling regularity must be independently verified')
    if 'time_axis_unit' in all_params and method not in SAMPLED:
        raise InputContractError('time_axis_unit is only valid for uniformly sampled methods')
    time_axis = None
    if method in SAMPLED:
        needs_rate = 'sampling_hz' in parameters
        step = verify_time_axis(data, kinds, all_params, needs_rate)
        time_axis = (dict(interval_seconds=step) if needs_rate or
                     'time_axis_unit' in all_params or Kind.DATETIME in
                     [kinds[i] for i,r in enumerate(data.roles) if r is Role.TIME]
                     else dict(interval_axis_units=step))
        if needs_rate:
            hz = _real(params.get('sampling_hz'), 'sampling_hz')
            if hz <= 0 or not math.isclose(hz, 1 / step, rel_tol=1e-8):
                raise InputContractError('Sampling frequency inconsistent with timestamps')
    args = {}
    for name, column in bindings.items():
        matrix = (method,name) in MATRIX
        cols = column if matrix else [column]
        if not isinstance(cols,list) or not cols or len(cols)>64 or any(not isinstance(c,str) for c in cols) or len(set(cols))!=len(cols):
            raise InputContractError('Invalid column binding')
        if any(c not in data.columns for c in cols):
            raise InputContractError('Unknown column binding')
        indices = [data.columns.index(c) for c in cols]
        legacy = LEGACY_CATEGORICAL(method, name)
        categorical = legacy or (method, name) in CATEGORICAL
        for idx in indices:
            if data.roles[idx] not in (Role.FEATURE, Role.TARGET):
                raise AuthorizationError('Scientific column required')
            if kinds[idx] not in (Kind.INTEGER,Kind.FLOAT,Kind.BOOLEAN) and not (categorical and kinds[idx] in (Kind.TEXT,Kind.CATEGORY)):
                raise InputContractError('Numeric schema required')
            if name in ('rows','instruments','predictor','moderator','mediator','propensity','probabilities') and data.roles[idx] is not Role.FEATURE:
                raise AuthorizationError('Predictor must be a feature')
            if (name=='target' or (method,name) in TARGET_BINDINGS) and data.roles[idx] is not Role.TARGET:
                raise AuthorizationError('Target role required')
        missing = sum(1 for row in data.rows for idx in indices if row[idx] is None)
        if missing:
            raise InputContractError(f'Missing observations require explicit handling ({missing} cells)')
        if legacy:
            values = [[row[idx] for idx in indices] for row in data.rows]
        elif categorical:
            values = [[_label(row[idx]) for idx in indices] for row in data.rows]
        else:
            values = [[float(row[idx]) for idx in indices] for row in data.rows]
        if not all(isinstance(v,str) or math.isfinite(v) for row in values for v in row):
            raise InputContractError('Nonfinite observations')
        args[name] = values if matrix else [row[0] for row in values]
    group_labels = None
    if method == 'cohen_kappa':
        # Numeric category codes are preserved as labels, not interpreted as distances.
        args = {k: [str(v) for v in values] for k, values in args.items()}
    if method == 'logrank_two_sample':
        labels = _ordered_labels(_label(v) for v in args['groups'])
        if len(labels) != 2:
            raise InputContractError('Exactly two groups required for log-rank comparison')
        group_labels = {'0': labels[0], '1': labels[1]}
        args['groups'] = [float(_label(v) == labels[1]) for v in args['groups']]
        args['events'] = [float(v) for v in args['events']]
        if any(v not in (0.0, 1.0) for v in args['events']):
            raise InputContractError('Binary event indicator required')
    if method in GROUPED:
        labels = sorted(set(args['group']))
        if not 2 <= len(labels) <= 64:
            raise ValueError('Expected 2–64 groups')
        group_labels = {str(i): _label(label) for i,label in enumerate(labels)}
        samples = [[v for v,g in zip(args['outcome'],args['group']) if g==label] for label in labels]
        if method in {'two_sample_inference','rank_comparison','permutation_mean'}:
            if len(samples)!=2: raise ValueError('Exactly two groups required')
            args = dict(first=samples[0],second=samples[1])
        else:
            if method=='rank_omnibus' and params.get('method','kruskal')!='kruskal':
                raise ValueError('Repeated-measure design not supported by independent groups')
            args = dict(groups=samples)
    if method in TABLES:
        a,b=args['first'],args['second']
        x,y=sorted(set(a)),sorted(set(b))
        if method=='paired_binary_test':
            if not set(x+y)<= {0.,1.}: raise ValueError('Binary codes required')
            x=y=[0.,1.]
        if max(len(x),len(y))>64: raise ValueError('Category limit exceeded')
        xi={v:i for i,v in enumerate(x)}; yi={v:i for i,v in enumerate(y)}
        table=[[0]*len(y) for _ in x]
        for v,w in zip(a,b): table[xi[v]][yi[w]]+=1
        group_labels = {'rows': [_label(v) for v in x], 'columns': [_label(v) for v in y]}
        args=dict(table=table)
    if method=='nominal_krippendorff':
        args['ratings']=[[str(v) for v in row] for row in args['ratings']]
    if method == 'beta_binomial_posterior':
        if set(params) & {'successes','trials'}: raise ValueError('Observation override prohibited')
        binary = args['binary']
        if not set(binary) <= {0.,1.}: raise ValueError('Binary observations required')
        args = dict(successes=int(sum(binary)), trials=len(binary))
    try:
        inspect.signature(function).bind(**args, **params)
    except TypeError as exc:
        raise InputContractError('Invalid method parameters') from exc
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result = function(**args, **params)
    if not isinstance(result, dict):
        raise InputContractError('Scientific method returned a non-mapping result')
    if group_labels is not None:
        result = dict(result, group_labels=group_labels)
    try:
        _hash(result)
    except (TypeError, ValueError) as exc:
        raise NumericalError('Nonfinite or non-serializable scientific result') from exc
    n = len(data.rows)
    receipt = dict(scope='TRAIN_CAPSULE_INTERNAL', capsule_sha256=expected,
                   dataset_hash=meta['dataset_hash'], split_hash=meta['split_hash'],
                   plan_digest=plan_record.digest, bindings=dict(bindings), result=result,
                   method=method, parameter_hash=_hash(all_params), input_binding_hash=_hash(bindings),
                   sample_size=n, valid_observation_count=n, missing_observation_count=0,
                   warnings=sorted({f'{w.category.__name__}: {w.message}' for w in caught}),
                   time_axis=time_axis,
                   authorization=False, os_isolation_verified=False)
    return dict(payload=receipt, sha256=_hash(receipt))
