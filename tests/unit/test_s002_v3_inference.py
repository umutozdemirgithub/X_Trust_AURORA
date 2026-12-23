import pytest
from scipy import stats
from xtrust.domain.research_inference import two_sample_inference, rank_comparison, variance_diagnostics, paired_inference
A=[1,3,4,8,9]; B=[2,4,5,6,7,8]
@pytest.mark.parametrize('method',['welch','student'])
def test_t(method):
    r=two_sample_inference(A,B,method); ref=stats.ttest_ind(A,B,equal_var=method=='student')
    assert r['statistic']==pytest.approx(ref.statistic); assert r['p_value']==pytest.approx(ref.pvalue)
    assert r['ci'][0]<r['difference']<r['ci'][1]
def test_rank():
    r=rank_comparison(A,B); assert r['u']==stats.mannwhitneyu(A,B).statistic
    assert -1<=r['rank_biserial']<=1
def test_variance():
    r=variance_diagnostics([A,B]); assert r['brown_forsythe']['p_value']==pytest.approx(stats.levene(A,B).pvalue)
def test_paired():
    r=paired_inference(A,B[:5]); assert r['p_value']==pytest.approx(stats.ttest_rel(A,B[:5]).pvalue)
@pytest.mark.parametrize('fn,args',[(two_sample_inference,([1,1],[2,2])),(paired_inference,([1,2],[1,2])),(variance_diagnostics,([[1,1],[2,2]],)),(rank_comparison,([1,float('nan')],[1,2]))])
def test_invalid(fn,args):
    with pytest.raises(ValueError): fn(*args)
