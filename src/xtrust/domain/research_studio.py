"""Research method descriptors and strict, observation-free request validation.

The registry is not an authorization boundary. Only the sealed local workbench
may submit the private worker operation.
"""
import inspect
import json

from .research_capsule import (CONTRACTS, MATRIX, ORDERED, SAMPLED, GROUPED, TABLES,
                               CATEGORICAL, LEGACY_CATEGORICAL, TARGET_BINDINGS,
                               verify_time_axis)
from .research_planner import METHODS, plan, _hash, _canonical
from .research_routing import inventory, DESIGN
from .train_capsule import decode_capsule
from .dataset import Role
from .schema import Kind

# One primary navigational family per current method, not exhaustive coverage.
FAMILIES = {
    'A01 · Profiling': 'descriptive_profile distribution_profile',
    'A02 · Experimental design': 'independent_t_power independent_t_sample_size proportion_precision_sample_size',
    'A03 · Assumptions': 'normality_screen shapiro_normality variance_diagnostics',
    'A04 · Parametric inference': 'two_sample_inference paired_inference welch_mean_difference one_way_anova',
    'A05 · Robust inference': 'rank_comparison rank_omnibus paired_wilcoxon_inference',
    'A06 · Association': 'association kendall_tau_b categorical_association categorical_cramers_v paired_binary_test',
    'A07 · Multiplicity and resampling': 'adjust_pvalues bootstrap_mean permutation_mean paired_permutation_mean',
    'A08 · Bayesian inference': 'beta_binomial_posterior normal_known_variance_posterior',
    'A09 · Regression': 'linear_regression simple_linear_inference generalized_linear_model ridge_regression quantile_regression regression_influence variance_inflation',
    'A10 · Clustered inference': 'cluster_robust_mean random_intercept_mixed_lm',
    'A11 · Moderation and structure': 'moderation_ols mediation_indirect_bootstrap',
    'A12 · Multivariate analysis': 'principal_components standardized_pca factorability exploratory_factor_analysis',
    'A13 · Clustering': 'cluster_profile cluster_silhouette_diagnostic',
    'A14 · Time series': 'sample_autocorrelation residual_autocorrelation autoregressive_forecast',
    'A15 · Causal inference': 'fixed_effects_panel instrumental_variables difference_in_differences propensity_overlap_diagnostic iptw_hajek_estimate',
    'A16 · Psychometrics': 'corrected_item_total_correlations cronbach_alpha binary_item_analysis',
    'A17 · Biomedical statistics': 'diagnostic_accuracy_binary bland_altman kaplan_meier logrank_two_sample',
    'A18 · Meta-analysis': 'fixed_effect_meta fixed_effect_meta_analysis random_effects_meta egger_small_study_test',
    'A19 · Process quality': 'individuals_moving_range process_capability process_capability_normal',
    'A20 · Reliability': 'weibull_lifetime weibull_complete_lifetimes exponential_failure_rate',
    'A21 · Signal analysis': 'spectral_profile coherence_profile time_frequency_profile paired_snr haar_decomposition',
    'A22 · Metrology': 'type_a_uncertainty combined_sum_uncertainty',
    'A23 · Survey analytics': 'weighted_survey_mean',
    'A24 · Agreement': 'cohen_kappa nominal_krippendorff',
    'A25 · Predictive evaluation': 'binary_brier_score binary_calibration_logistic',
}
PREDICTORS = frozenset({'rows','instruments','predictor','moderator','mediator','propensity','probabilities'})
_NUMERIC = {'integer','float','boolean'}


def input_names(method):
    """Kernel arguments supplied solely by projections, including transformed inputs."""
    if method in GROUPED:
        return {'first','second'} if method in ('two_sample_inference','rank_comparison','permutation_mean') else {'groups'}
    if method in TABLES:
        return {'table'}
    if method == 'beta_binomial_posterior':
        return {'successes','trials'}
    return set(CONTRACTS.get(method, ()))


def descriptor(method):
    route = inventory().get(method)
    if route is None:
        raise ValueError('Unknown research method')
    bindings = []
    for name in CONTRACTS.get(method, ()):
        bindings.append(dict(name=name, matrix=(method,name) in MATRIX,
            role='target' if name=='target' or (method,name) in TARGET_BINDINGS else
                 'feature' if name in PREDICTORS else 'scientific',
            categorical=bool(LEGACY_CATEGORICAL(method,name) or (method,name) in CATEGORICAL)))
    options = []
    for name,p in inspect.signature(METHODS[method]).parameters.items():
        if name in input_names(method):
            continue
        required = p.default is inspect.Parameter.empty
        options.append(dict(name=name, required=required, default='' if required else _canonical(p.default)))
    if method in SAMPLED:
        options.append(dict(name='time_axis_unit',required=False,default='',hint='Numeric axes: "s", "ms", "us", "min", "h", or "d"; omit for ISO timestamps.'))
    return dict(method=method, route=route, bindings=bindings, parameters=options,
                ordered=method in ORDERED, uniformly_sampled=method in SAMPLED,
                executable=route in ('training','design'),
                description=inspect.getdoc(METHODS[method]) or '')


def catalog():
    rows=[]
    for family,names in FAMILIES.items():
        for method in names.split():
            rows.append(dict(descriptor(method),family=family))
    if len(rows)!=len(METHODS) or {r['method'] for r in rows}!=set(METHODS):
        raise RuntimeError('Research catalog does not match registry')
    return rows


def eligible_columns(binding,schema):
    roles = {'feature','target'} if binding['role']=='scientific' else {binding['role']}
    kinds = _NUMERIC | ({'text','category'} if binding['categorical'] else set())
    return [c['name'] for c in schema if c['role'] in roles and c['kind'] in kinds]


def _parameters(method, parameters):
    if type(parameters) is not dict or len(_canonical(parameters).encode())>65536:
        raise ValueError('Invalid research parameter budget')
    desc=descriptor(method)
    allowed={p['name'] for p in desc['parameters']}
    required={p['name'] for p in desc['parameters'] if p['required']}
    if not required<=set(parameters)<=allowed:
        raise ValueError('Unexpected or missing scientific parameters')
    # Observation arguments never appear as configurable parameters.
    if set(parameters)&(input_names(method)|set(CONTRACTS.get(method,()))):
        raise ValueError('Observation override prohibited')


def prepare_request(raw,sha,options):
    if type(options) is not dict or set(options)!={'method','bindings','parameters'}:
        raise ValueError('Invalid research request')
    method,bindings,parameters=(options[k] for k in ('method','bindings','parameters'))
    if method not in CONTRACTS or type(bindings) is not dict or set(bindings)!=set(CONTRACTS[method]):
        raise ValueError('Unsupported research input contract')
    _parameters(method,parameters)
    data,kinds,meta=decode_capsule(raw,sha)
    schema=[dict(name=n,role=r.value,kind=k.value) for n,r,k in zip(data.columns,data.roles,kinds)]
    seen=set()
    for binding in descriptor(method)['bindings']:
        v=bindings[binding['name']]
        cols=v if binding['matrix'] else [v]
        if type(cols) is not list or not 1<=len(cols)<=64 or any(type(c) is not str for c in cols):
            raise ValueError('Invalid binding')
        if len(set(cols))!=len(cols) or seen.intersection(cols) or not set(cols)<=set(eligible_columns(binding,schema)):
            raise ValueError('Incompatible or repeated scientific columns')
        seen.update(cols)
    if method in ORDERED and (meta['split_method'] not in ('temporal','rolling') or not meta['ordered_train']):
        raise PermissionError('Chronological training split required')
    return plan(method,sha,parameters), data, kinds, meta


def validate_receipt(receipt,raw,sha,options):
    """Bind returned worker receipt to original request, including projection lineage."""
    record,data,kinds,meta=prepare_request(raw,sha,options)
    if type(receipt) is not dict or set(receipt)!={'payload','sha256'} or type(receipt['payload']) is not dict:
        raise ValueError('Invalid research receipt')
    p=receipt['payload']
    expect=dict(scope='TRAIN_CAPSULE_INTERNAL',capsule_sha256=sha,dataset_hash=meta['dataset_hash'],
                split_hash=meta['split_hash'],plan_digest=record.digest,bindings=options['bindings'],
                method=options['method'],parameter_hash=_hash(options['parameters']),
                input_binding_hash=_hash(options['bindings']),sample_size=len(data.rows),
                valid_observation_count=len(data.rows),missing_observation_count=0,
                authorization=False,os_isolation_verified=False)
    method=options['method']; params=options['parameters']
    axis=None
    if method in SAMPLED:
        rate='sampling_hz' in inspect.signature(METHODS[method]).parameters
        step=verify_time_axis(data,kinds,params,rate)
        physical=rate or 'time_axis_unit' in params or any(k is Kind.DATETIME and r is Role.TIME for k,r in zip(kinds,data.roles))
        axis={'interval_seconds' if physical else 'interval_axis_units':step}
    expect['time_axis']=axis
    if set(p)!=set(expect)|{'result','warnings'} or any(_canonical(p[k])!=_canonical(v) for k,v in expect.items()):
        raise ValueError('Research receipt request binding mismatch')
    if type(p['result']) is not dict or type(p['warnings']) is not list or any(type(w) is not str for w in p['warnings']):
        raise ValueError('Invalid research output')
    if _hash(p)!=receipt['sha256']:
        raise ValueError('Research receipt digest mismatch')


def prospective(method,parameters):
    from .research_routing import run_design
    if method not in DESIGN:
        raise ValueError('Only prospective design methods allowed')
    _parameters(method,parameters)
    return run_design(method,parameters)
