import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer, pipeline_id


def test_interactions_numeric_only_with_overrides():
    t=build_transformer([0,2],[1],{'engineering':'interaction','scaling':'none','columns':{'b':{'scaling':'none'}}},['a','cat','b'])
    t.fit(np.array([[1,'x',2],[3,'y',4],[5,'x',6]],dtype=object))
    np.testing.assert_allclose(t.transform(np.array([[7,'unknown',8]],dtype=object)),[[7,8,56,0,0]])


def test_variance_threshold_fitted_only_on_training():
    t=build_transformer([0,1],[],{'scaling':'none','selection':'variance_001'})
    t.fit([[1,0.01],[2,0.02],[3,0.03]])
    np.testing.assert_allclose(t.transform([[4,1000]]),[[4]])
    assert t.named_steps['selection'].get_support().tolist()==[True,False]


def test_interaction_requires_two_features():
    with pytest.raises(ValueError): build_transformer([0],[],{'engineering':'interaction'})


def test_identity_changes():
    assert pipeline_id({'preprocessing':{'engineering':'interaction'}})!=pipeline_id({'preprocessing':{'engineering':'quadratic'}})
