import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer, pipeline_id

@pytest.mark.parametrize('method,y', [('f_regression_50',np.arange(8)),('f_classification_50',np.repeat([0,1],4))])
def test_supervised_filter_fold_local(method,y):
    x=np.column_stack([y + np.arange(8)*0.01, [0,1,0,1,0,1,0,1]])
    t=build_transformer([0,1],[],{'scaling':'none','selection':method})
    t.fit(x,y)
    assert t.named_steps['selection'].get_support().tolist()==[True,False]
    np.testing.assert_allclose(t.transform([[9,99999]]),[[9]])
    assert t.named_steps['selection'].get_support().tolist()==[True,False]

def test_policy_identity():
    assert pipeline_id({'preprocessing':{'selection':'f_regression_50'}})!=pipeline_id({'preprocessing':{'selection':'f_classification_50'}})
