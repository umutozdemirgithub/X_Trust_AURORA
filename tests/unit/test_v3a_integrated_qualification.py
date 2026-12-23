"""Exercise every V3-A extension through real train capsule and audit routing."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_capsule import create_capsule, decode_capsule
from xtrust.domain.research_audit import ResearchJournal
from xtrust.domain.research_capsule import verify_time_axis, CONTRACTS
from xtrust.domain.research_planner import METHODS, V3A_MODULES, plan, _hash
from xtrust.domain.research_routing import run_design
from xtrust.domain.research_workflow import execute
from xtrust.domain.research_v3a_bayes import normal_known_variance_posterior
from xtrust.domain.research_v3a_causal import weighted_survey_mean, propensity_overlap_diagnostic
from xtrust.domain.research_v3a_timeseries import sample_autocorrelation

CASES = {
    'distribution_profile': ({'values':'x'}, {}),
    'shapiro_normality': ({'values':'x'}, {}),
    'welch_mean_difference': ({'first':'x','second':'z'}, {}),
    'paired_wilcoxon_inference': ({'first':'x','second':'z'}, {}),
    'kendall_tau_b': ({'first':'x','second':'z'}, {}),
    'paired_permutation_mean': ({'first':'x','second':'z'}, {'resamples':99}),
    'categorical_cramers_v': ({'first':'group','second':'binary'}, {}),
    'simple_linear_inference': ({'predictor':'x','target':'y'}, {}),
    'cluster_robust_mean': ({'values':'y','groups':'group'}, {}),
    'moderation_ols': ({'predictor':'x','moderator':'z','target':'y'}, {}),
    'standardized_pca': ({'rows':['x','z']}, {}),
    'cluster_silhouette_diagnostic': ({'rows':['x','z'],'groups':'group'}, {}),
    'sample_autocorrelation': ({'values':'x'}, {'max_lag':4,'time_axis_unit':'s'}),
    'propensity_overlap_diagnostic': ({'propensity':'p','treatment':'binary'}, {}),
    'iptw_hajek_estimate': ({'propensity':'p','treatment':'binary','target':'y'}, {}),
    'weighted_survey_mean': ({'values':'x','weights':'se'}, {}),
    'corrected_item_total_correlations': ({'values':['x','z','duration']}, {}),
    'diagnostic_accuracy_binary': ({'reference':'truth','predicted':'binary'}, {}),
    'egger_small_study_test': ({'estimates':'x','standard_errors':'se'}, {}),
    'exponential_failure_rate': ({'durations':'duration','events':'binary'}, {}),
    'fixed_effect_meta_analysis': ({'estimates':'x','standard_errors':'se'}, {}),
    'type_a_uncertainty': ({'values':'x'}, {}),
    'process_capability_normal': ({'values':'x'}, {'lower_spec':-5,'upper_spec':5}),
    'weibull_complete_lifetimes': ({'values':'duration'}, {'mission_time':3}),
    'normal_known_variance_posterior': ({'values':'x'}, {'observation_sd':1}),
    'random_intercept_mixed_lm': ({'rows':['x','z'],'target':'mixed_y','groups':'mixed_group'}, {}),
    'mediation_indirect_bootstrap': ({'predictor':'x','mediator':'z','target':'y'}, {'resamples':199}),
    'autoregressive_forecast': ({'values':'x'}, {'lags':1,'horizon':3,'time_axis_unit':'s'}),
    'binary_calibration_logistic': ({'probabilities':'p','target':'truth'}, {}),
    'binary_brier_score': ({'probabilities':'p','target':'truth'}, {}),
}

@pytest.fixture
def capsule():
    rng=np.random.default_rng(45)
    rows=[]
    for i in range(120):
        x,z=rng.normal(size=2)
        y=2*x+z+x*z+rng.normal()
        rows.append((i,float(x),float(z),float(y),i%2,(i//2)%2,
                     str(i%3),.2+.1*(i%6),.1+.01*i,1.+i/10,
                     'private-'+str(i),str(i%6),float(2*x+z+3*(i%6)+rng.normal(scale=.5))))
    data=Dataset(('time','x','z','y','binary','truth','group','p','se','duration','id','mixed_group','mixed_y'),
                 tuple(rows),(Role.TIME,Role.FEATURE,Role.FEATURE,Role.TARGET,
                 Role.FEATURE,Role.TARGET,Role.FEATURE,Role.FEATURE,Role.FEATURE,
                 Role.FEATURE,Role.ID,Role.FEATURE,Role.TARGET))
    kinds=(Kind.INTEGER,Kind.FLOAT,Kind.FLOAT,Kind.FLOAT,Kind.INTEGER,Kind.INTEGER,
           Kind.CATEGORY,Kind.FLOAT,Kind.FLOAT,Kind.FLOAT,Kind.TEXT,Kind.CATEGORY,Kind.FLOAT)
    split=generate_split(data,kinds,method='temporal')
    raw,sha=create_capsule(data,kinds,split)
    projected,_,_=decode_capsule(raw,sha)
    assert len(projected.rows)==len(split.train)
    assert b'private-' not in raw
    assert [r[0] for r in projected.rows]==list(split.train)
    return raw,sha

def test_every_extension_is_accounted_for():
    registered={name for name,fn in METHODS.items() if fn.__module__ in {m.__name__ for m in V3A_MODULES}}
    assert registered==set(CASES)|{'proportion_precision_sample_size'}
    assert set(CASES)<=set(CONTRACTS)

@pytest.mark.parametrize('method',sorted(CASES))
def test_extension_audited_real_training(method,capsule,tmp_path):
    raw,sha=capsule
    bindings,params=CASES[method]
    journal=ResearchJournal(tmp_path/'journal.db')
    result=execute(journal,raw,sha,plan(method,sha,params),bindings)
    payload=result['output']['receipt']['payload']
    assert payload['method']==method and payload['scope']=='TRAIN_CAPSULE_INTERNAL'
    assert payload['sample_size']==72 and payload['capsule_sha256']==sha
    assert not payload['authorization'] and not payload['os_isolation_verified']
    assert result['sha256']==_hash(result['output'])
    assert journal.verify()==result['journal_anchor']
    json.dumps(payload,allow_nan=False)
    journal.verify_completion(result['journal_anchor'],result['output']['run_id'],result['sha256'])
    if method=='distribution_profile':
        projected,_,_=decode_capsule(raw,sha)
        assert payload['result']['mean']==pytest.approx(np.mean([r[1] for r in projected.rows]))

def test_prospective_design_route():
    result=run_design('proportion_precision_sample_size',{'margin':.05})
    assert result['payload']['result']['sample_size']==385
    assert result['sha256']==_hash(result['payload'])

@pytest.mark.parametrize('method',sorted(CASES))
def test_extension_rejects_unbound_input_override(method,capsule,tmp_path):
    raw,sha=capsule
    bindings,params=CASES[method]
    name=next(iter(bindings))
    journal=ResearchJournal(tmp_path/'journal.db')
    with pytest.raises(ValueError):
        execute(journal,raw,sha,plan(method,sha,{**params,name:[1,2,3]}),bindings)

def test_epoch_precision():
    a=10**18
    data=SimpleNamespace(roles=[Role.TIME],rows=[[a],[a+1],[a+2]])
    assert verify_time_axis(data,[Kind.INTEGER],{'time_axis_unit':'us'},True)==1e-6
    data.rows=[[a],[a+1],[a+3]]
    with pytest.raises(ValueError):
        verify_time_axis(data,[Kind.INTEGER],{'time_axis_unit':'us'},True)
    data.rows=[[1e12],[1e12+.0001220703125],[1e12+.0003662109375]]
    with pytest.raises(ValueError):
        verify_time_axis(data,[Kind.FLOAT],{'time_axis_unit':'s'},True)

def test_scaled_numerics():
    q=normal_known_variance_posterior([2,2,2],1e-200,prior_sd=1e-200)
    assert q['posterior_mean']==pytest.approx(1.5)
    assert q['posterior_sd']/1e-200==pytest.approx(.5)
    assert weighted_survey_mean([1,3],[1e308,1e308])['estimate']==pytest.approx(2)
    q=propensity_overlap_diagnostic([1e-310,.5,.5,.5],[1,1,0,0])
    assert q['treated_ess']==pytest.approx(1)
    assert sample_autocorrelation([1e200,2e200,3e200,4e200],3)['autocorrelation']==pytest.approx([1,.25,-.3,-.45])

def test_sampled_acf_requires_regular_axis(capsule,tmp_path):
    raw,sha=capsule
    data,kinds,_=decode_capsule(raw,sha)
    rows=tuple((r[0]*2+(r[0]//2),*r[1:]) for r in data.rows)
    irregular=Dataset(data.columns,rows,data.roles)
    raw,sha=create_capsule(irregular,kinds,generate_split(irregular,kinds,method='temporal'))
    with pytest.raises(ValueError):
        execute(ResearchJournal(tmp_path/'journal.db'),raw,sha,
                plan('sample_autocorrelation',sha,{'max_lag':4}),{'values':'x'})
