import numpy as np
import pytest
from scipy import stats
from xtrust.domain.research_extended import association,normality_screen,categorical_association,paired_binary_test,linear_regression

@pytest.mark.parametrize('method,ref',[('pearson',stats.pearsonr),('spearman',stats.spearmanr),('kendall',stats.kendalltau)])
def test_association(method,ref):
    x=[1,2,3,4,5]; y=[3,1,4,5,2]
    assert association(x,y,method)['statistic']==pytest.approx(ref(x,y).statistic)

def test_normality():
    x=[1,2,3,4,7,8]; assert normality_screen(x)['shapiro']['p_value']==pytest.approx(stats.shapiro(x).pvalue)

def test_categorical():
    x=[[12,8],[5,15]]; assert categorical_association(x)['p_value']==pytest.approx(stats.chi2_contingency(x,correction=False).pvalue)
    assert categorical_association(x,'fisher')['p_value']==pytest.approx(stats.fisher_exact(x).pvalue)

def test_mcnemar():
    assert paired_binary_test([[10,2],[8,12]])['p_value']==pytest.approx(stats.binomtest(2,10).pvalue)

def test_ols():
    import statsmodels.api as sm
    x=np.arange(10.)[:,None]; y=2*x[:,0]+np.array([1,0,2,1,3,2,0,1,3,2]); r=linear_regression(x,y); ref=sm.OLS(y,sm.add_constant(x)).fit()
    np.testing.assert_allclose(r['coefficients'],ref.params); np.testing.assert_allclose(r['p_values'],ref.pvalues); np.testing.assert_allclose(r['ci'],ref.conf_int())

def test_invalid():
    with pytest.raises(ValueError): association([1,1,1],[1,2,3])
    with pytest.raises(ValueError): categorical_association([[1,-1],[2,3]])
    with pytest.raises(ValueError): linear_regression([[1],[1],[1]],[1,2,3])
