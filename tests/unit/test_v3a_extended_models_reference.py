"""Analytical and independent library references for four new V3-A methods."""
import numpy as np
import pytest
from scipy.special import expit
from scipy.stats import norm
from statsmodels.regression.mixed_linear_model import MixedLM
from statsmodels.tsa.ar_model import AutoReg
import statsmodels.api as sm
from xtrust.domain.research_v3a_extended_models import (
    random_intercept_mixed_lm,mediation_indirect_bootstrap,
    autoregressive_forecast,binary_calibration_logistic)

def test_random_intercept_reference():
    rng=np.random.default_rng(42);g=np.repeat(np.arange(12),20)
    x=rng.normal(size=(len(g),2));y=1+x@np.array([2.,-.5])+rng.normal(0,2,12)[g]+rng.normal(0,.5,len(g))
    ref=MixedLM(y,sm.add_constant(x),groups=g).fit(reml=True,method='lbfgs')
    r=random_intercept_mixed_lm(x,y,g)
    assert r['fixed_effects']==pytest.approx(ref.fe_params)
    assert r['standard_errors']==pytest.approx(ref.bse_fe)
    assert r['random_intercept_variance']==pytest.approx(ref.cov_re[0,0])
    assert r['icc']==pytest.approx(ref.cov_re[0,0]/(ref.cov_re[0,0]+ref.scale))

def test_mediation_reference_and_repeatability():
    rng=np.random.default_rng(10)
    x=rng.normal(size=200); m=2*x+rng.normal(size=200); y=3*m+x+rng.normal(size=200)
    a=sm.OLS(m,sm.add_constant(x)).fit().params[1]
    b=sm.OLS(y,sm.add_constant(np.column_stack([x,m]))).fit().params
    r=mediation_indirect_bootstrap(x,m,y,199,123)
    assert r['indirect_effect']==pytest.approx(a*b[2])
    assert r['total_effect']==pytest.approx(r['direct_effect']+r['indirect_effect'])
    assert r==mediation_indirect_bootstrap(x,m,y,199,123)
    assert r['causal_identification'] is False

def test_ar_reference():
    rng=np.random.default_rng(18); x=[0.]
    for e in rng.normal(size=300): x.append(.4+.65*x[-1]+e)
    ref=AutoReg(x,lags=1,trend='c').fit()
    r=autoregressive_forecast(x,1,5)
    assert r['coefficients']==pytest.approx(ref.params)
    assert r['forecast']==pytest.approx(ref.predict(start=len(x),end=len(x)+4))
    width=np.diff(r['prediction_intervals'],axis=1).ravel()
    assert width[0]==pytest.approx(2*norm.isf(.025)*np.sqrt(r['innovation_variance']))
    assert np.all(np.diff(width)>0)

def test_logistic_calibration_reference():
    rng=np.random.default_rng(11);z=rng.normal(size=500);p=expit(z)
    y=rng.binomial(1,expit(.3+.7*z))
    ref=sm.GLM(y,sm.add_constant(z),family=sm.families.Binomial()).fit()
    r=binary_calibration_logistic(p,y)
    assert [r['intercept'],r['slope']]==pytest.approx(ref.params)
    assert r['brier_score']==pytest.approx(np.mean((p-y)**2))
    assert r['slope_ci']==pytest.approx(ref.conf_int()[1])

@pytest.mark.parametrize('fn,args',[
    (random_intercept_mixed_lm,(np.ones((20,1)),np.arange(20),[0]*20)),
    (mediation_indirect_bootstrap,(np.arange(25),np.arange(25),np.arange(25))),
    (autoregressive_forecast,(np.ones(40),)),
    (binary_calibration_logistic,([0.,1.]*10,[0,1]*10)),
])
def test_invalid(fn,args):
    with pytest.raises(ValueError): fn(*args)
