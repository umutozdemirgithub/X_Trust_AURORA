import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer, pipeline_id

@pytest.mark.parametrize('method', ['mi_regression_50','mi_classification_50','embedded_regression','embedded_classification','rfe_regression_50','rfe_classification_50'])
def test_selection(method):
    rng=np.random.default_rng(42)
    x=rng.normal(size=(100,4)); y=x[:,0] if 'regression' in method else (x[:,0]>0).astype(int)
    policy={'selection':method}
    t=build_transformer(list(range(4)),[],policy).fit(x,y)
    before=t.transform(x[:3]); t.transform(np.full((2,4),9999.))
    np.testing.assert_allclose(t.transform(x[:3]),before)
    assert 0<before.shape[1]<=4
    assert pipeline_id({'preprocessing':policy})!=pipeline_id({})
