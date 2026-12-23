import numpy as np
import pytest
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import acorr_ljungbox
from xtrust.domain.research_diagnostics import variance_inflation,residual_autocorrelation,one_way_anova

def test_vif():
    x=np.random.default_rng(42).normal(size=(100,4)); x[:,1]+=x[:,0]
    expected=[variance_inflation_factor(np.column_stack([np.ones(100),x]),i) for i in range(1,5)]
    assert variance_inflation(x)['vif']==pytest.approx(expected)

def test_autocorrelation():
    x=np.random.default_rng(42).normal(size=100)
    r=residual_autocorrelation(x,5); ref=acorr_ljungbox(x,lags=[5],return_df=True)
    assert r['ljung_box']==pytest.approx(ref.lb_stat.iloc[0]); assert r['p_value']==pytest.approx(ref.lb_pvalue.iloc[0])

def test_anova():
    g=[[1,2,4],[3,4,7],[5,6,8]]; r=one_way_anova(g); f,p=stats.f_oneway(*g)
    assert r['f']==pytest.approx(f); assert r['p_value']==pytest.approx(p)

@pytest.mark.parametrize('fn,args',[(variance_inflation,([[1,1],[2,2],[3,3]],)),(residual_autocorrelation,([1,1,1,1],2)),(one_way_anova,([[1,1],[2,2]],))])
def test_invalid(fn,args):
    with pytest.raises(ValueError): fn(*args)
