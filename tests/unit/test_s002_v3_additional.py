import pytest
import numpy as np
from xtrust.domain.research_additional import fixed_effects_panel,difference_in_differences,nominal_krippendorff

def test_panel():
    import statsmodels.api as sm
    x=np.array([1,2,4,2,5,7,3,4,8.]); g=np.repeat([0,1,2],3); y=2*x+g*10+np.array([0,1,-1,1,0,2,0,-1,1])
    ref=sm.OLS(y,np.column_stack([x,g==0,g==1,g==2])).fit()
    r=fixed_effects_panel(x[:,None],y,g)
    assert r['coefficients'][0]==pytest.approx(ref.params[0]); assert r['standard_errors'][0]==pytest.approx(ref.bse[0])

def test_did():
    r=difference_in_differences([1,2,3],[2,4,6],[2,3,4],[6,8,10]); assert r['estimate']==pytest.approx(3)

def test_alpha():
    assert nominal_krippendorff([['a','a'],['b','b']])['alpha']==1
    assert nominal_krippendorff([['a','b'],['a','b']])['alpha']==pytest.approx(-.5)
    with pytest.raises(ValueError): nominal_krippendorff([['a','a']])
