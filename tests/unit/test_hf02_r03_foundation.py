import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer

@pytest.mark.parametrize('scaling',['standard','robust','minmax','none'])
def test_custom_transformer_fit_only(scaling):
    t=build_transformer([0],[],{'scaling':scaling,'numeric_imputation':'mean'})
    t.fit(np.array([[1.],[3.],[np.nan]]))
    assert t.named_transformers_['numeric']['impute'].statistics_[0]==2
    t.transform(np.array([[10000.],[np.nan]]))
    assert t.named_transformers_['numeric']['impute'].statistics_[0]==2

@pytest.mark.parametrize('policy',[{'scaling':'unknown'},{'holdout':True}])
def test_reject_unknown(policy):
    with pytest.raises(ValueError): build_transformer([0],[],policy)
