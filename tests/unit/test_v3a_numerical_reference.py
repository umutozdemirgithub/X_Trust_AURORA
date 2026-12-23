"""Independent numerical reference checks for V3-A additions."""
import numpy as np
import pytest
from scipy import stats
from xtrust.domain import research_v3a_profiling as p, research_v3a_inference as i, research_v3a_association as a, research_v3a_design as d, research_v3a_regression as r, research_v3a_bayes as b, research_v3a_engineering as e, research_v3a_multivariate as m, research_v3a_timeseries as t, research_v3a_biomedical as h, research_v3a_psychometrics as y, research_v3a_mixed as g, research_v3a_causal as c
from xtrust.domain.research_planner import METHODS
from xtrust.domain.research_capsule import CONTRACTS

def test_profile():
    assert p.distribution_profile([1,2,3,4])['mean']==2.5
    assert p.shapiro_normality([1,2,3,4])['p_value']==pytest.approx(stats.shapiro([1,2,3,4]).pvalue)
def test_welch():
    x=[1,2,3,4]; z=[3,5,8,9]
    assert i.welch_mean_difference(x,z)['p_value']==pytest.approx(stats.ttest_ind(x,z,equal_var=False).pvalue)
def test_kendall():
    assert a.kendall_tau_b([1,2,3],[3,2,1])['estimate']==-1
def test_design():
    assert d.proportion_precision_sample_size(.05)['sample_size']==385
def test_regression():
    assert r.simple_linear_inference([1,2,3,4],[3,5,7,9])['slope']==pytest.approx(2)
def test_bayes():
    q=b.normal_known_variance_posterior([2,2,2],1)
    assert q['posterior_mean']==pytest.approx(1.5)
    assert q['posterior_sd']==pytest.approx(.5)
def test_metrology():
    assert e.type_a_uncertainty([1,2,3])['standard_uncertainty']==pytest.approx(1/np.sqrt(3))
def test_pca():
    assert sum(m.standardized_pca([[1,2],[2,4],[3,6]])['explained_variance_ratio'])==pytest.approx(1)
def test_acf():
    assert t.sample_autocorrelation([1,2,3,4],1)['autocorrelation']==pytest.approx([1,.25])
def test_diagnostic():
    q=h.diagnostic_accuracy_binary([0,0,1,1],[0,1,1,1])
    assert q['sensitivity']==1 and q['specificity']==.5
def test_items():
    q=y.corrected_item_total_correlations([[1,2,3],[2,4,6],[3,6,9]])
    assert all(v['correlation']==pytest.approx(1) for v in q['items'])
def test_clusters():
    q=g.cluster_robust_mean([1,1,2,2,3,3],['a','a','b','b','c','c'])
    assert q['standard_error']==pytest.approx(1/np.sqrt(3))
def test_overlap():
    q=c.propensity_overlap_diagnostic([.5]*4,[0,1,0,1])
    assert q['treated_ess']==2 and q['control_ess']==2
    assert q['causal_identification'] is False
def test_registry():
    for module in (p,i,a,d,r,b,e,m,t,h,y,g,c):
        for name in module.CONTRACTS:
            assert name in METHODS and name in CONTRACTS
    assert 'proportion_precision_sample_size' in METHODS
