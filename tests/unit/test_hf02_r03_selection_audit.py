import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer
from xtrust.domain.feature_selection import fitted_selection_audit

@pytest.mark.parametrize('method', ['variance_zero','f_regression_50','mi_regression_50','rfe_regression_50','embedded_regression'])
def test_audit(method):
    x=np.random.default_rng(42).normal(size=(100,4)); y=x[:,0]; x[:,3]=1
    t=build_transformer(list(range(4)),[],{'selection':method}).fit(x,y)
    a=fitted_selection_audit(t)
    assert a['selected_count']==t.transform(x).shape[1]
    assert sorted(a['selected_positions']+a['excluded_positions'])==list(range(a['input_count']))
    t.transform(np.full((3,4),9999.))
    assert fitted_selection_audit(t)==a

def test_unfitted_rejected():
    with pytest.raises(ValueError):
        fitted_selection_audit(build_transformer([0],[],{}))

@pytest.mark.parametrize('engineering',['none','quadratic','interaction'])
def test_named_audit(engineering):
    x=np.array([[i, i%3, 'a' if i%2 else 'b'] for i in range(1,40)],dtype=object)
    names=['radiation','humidity','category']
    t=build_transformer([0,1],[2],{'engineering':engineering,'selection':'variance_zero','outliers':'quantile_clip','transformation':'signed_log1p'},names).fit(x)
    a=fitted_selection_audit(t,names)
    assert len(a['selected_names'])==t.transform(x).shape[1]
    assert any('radiation' in n for n in a['selected_names'])
    assert any('category' in n for n in a['selected_names'])
    assert len(set(a['selected_names']+a['excluded_names']))==a['input_count']
    t.transform(np.array([[999,999,'unseen']],dtype=object))
    assert fitted_selection_audit(t,names)==a
    with pytest.raises(ValueError): fitted_selection_audit(t,['duplicate','duplicate','category'])
