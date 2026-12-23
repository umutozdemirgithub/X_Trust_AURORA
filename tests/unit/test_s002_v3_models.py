import numpy as np
import pytest
from scipy import stats
from xtrust.domain.research_models import *
from xtrust.domain.research_planner import METHODS

@pytest.mark.parametrize('family',['binomial','poisson'])
def test_glm(family):
    import statsmodels.api as sm
    rng=np.random.default_rng(12); x=rng.normal(size=(300,2)); y=rng.binomial(1,.5,size=300) if family=='binomial' else rng.poisson(np.exp(.2+x[:,0]*.3))
    f=sm.families.Binomial() if family=='binomial' else sm.families.Poisson()
    r=sm.GLM(y,sm.add_constant(x),family=f).fit()
    assert np.allclose(generalized_linear_model(x,y,family)['coefficients'],r.params)

def test_quantile():
    rng=np.random.default_rng(2); x=rng.normal(size=(300,1)); y=2*x[:,0]+rng.normal(size=300)
    assert abs(quantile_regression(x,y)['coefficients'][1]-2)<.3

def test_iv():
    rng=np.random.default_rng(3); z=rng.normal(size=(1000,1)); u=rng.normal(size=1000); x=z+u[:,None]; y=3*x[:,0]+u
    assert abs(instrumental_variables(x,y,z)['coefficients'][1]-3)<.2

@pytest.mark.parametrize('method',['kruskal','friedman'])
def test_rank(method):
    a=[[1,2,4,8],[2,5,6,9],[3,4,8,10]]
    assert rank_omnibus(a,method)['p_value']==pytest.approx(getattr(stats, 'kruskal' if method=='kruskal' else 'friedmanchisquare')(*a).pvalue)

def test_beta():
    assert beta_binomial_posterior(3,8)['mean']==.4
    with pytest.raises(ValueError): beta_binomial_posterior(9,8)

def test_meta():
    r=fixed_effect_meta([1,3],[1,1]); assert r['effect']==2 and r['se']==pytest.approx(2**-.5)
    with pytest.raises(ValueError): fixed_effect_meta([1,2],[0,1])

def test_registry():
    assert {'generalized_linear_model','quantile_regression','instrumental_variables','rank_omnibus','beta_binomial_posterior','fixed_effect_meta'}<=set(METHODS)
