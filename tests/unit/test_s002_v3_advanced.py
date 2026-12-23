import numpy as np
import pytest
from xtrust.domain import research_advanced as a
from xtrust.domain.research_capsule import run_training_analysis
from xtrust.domain.research_planner import plan
from tests.unit.test_s002_v3_capsule import real_capsule

@pytest.fixture
def data():
    rng=np.random.default_rng(42); x=rng.normal(size=(100,4)); y=2*x[:,0]+rng.normal(size=100)*.2
    return x,y

def test_descriptive():
    assert a.descriptive_profile([1,2,3])['mean']==2

def test_bootstrap():
    assert a.bootstrap_mean([1,2,3],100)==a.bootstrap_mean([1,2,3],100)

def test_permutation():
    assert a.permutation_mean(list(range(10)),list(range(20,30)),100)['p_value']<.05

def test_influence(data):
    x,y=data; r=a.regression_influence(x,y); assert sum(r['leverage'])==pytest.approx(5)

def test_ridge(data):
    x,y=data; assert a.ridge_regression(x,y)['coefficients'][0]==pytest.approx(2,abs=.1)

def test_weibull():
    assert a.weibull_lifetime([1,2,3,4,5,6])['shape']>0

def test_factor(data):
    x,_=data; assert np.asarray(a.exploratory_factor_analysis(x)['loadings']).shape==(4,2)

def test_cluster(data):
    x,_=data; assert sum(a.cluster_profile(x)['sizes'])==100

@pytest.mark.parametrize('method,bindings', [('descriptive_profile',{'values':'x'}),('bootstrap_mean',{'values':'x'}),('regression_influence',{'rows':['x'],'target':'y'}),('ridge_regression',{'rows':['x'],'target':'y'} )])
def test_real_capsule(real_capsule,method,bindings):
    raw,sha=real_capsule; assert run_training_analysis(raw,sha,plan(method,sha,{}),bindings)['payload']['authorization'] is False
