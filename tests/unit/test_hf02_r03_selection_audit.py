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
