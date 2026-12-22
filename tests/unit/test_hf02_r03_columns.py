import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer, pipeline_id
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate, validate_receipt
from tests.unit.test_s002_capsule_cv import CapsuleCVTests as Fixture

def test_independent_columns():
    t=build_transformer([0,1],[],{'scaling':'none','columns':{'a':{'numeric_imputation':'mean'},'b':{'scaling':'standard'}}},['a','b'])
    t.fit([[1,10],[3,20],[8,30]])
    np.testing.assert_allclose(t.transform([[np.nan,20]]),[[4,0]])
    t.transform([[10000,10000]])
    np.testing.assert_allclose(t.transform([[np.nan,20]]),[[4,0]])

@pytest.mark.parametrize('columns',[{'unknown':{'scaling':'none'}},{'a':{'categorical_imputation':'constant'}},{'a':{'scaling':'bad'}}])
def test_invalid_columns(columns):
    with pytest.raises(ValueError): build_transformer([0],[],{'columns':columns},['a'])

def test_bound_cv():
    raw,sha,options=Fixture().fixture(); p=options['protocol']['payload']
    options['protocol']=draft_protocol(raw,sha,problem=p['problem'],method=p['method'],folds=len(p['folds']),metrics=p['metrics'],preprocessing={'columns':{p['features'][0]:{'scaling':'none'}}})
    result=evaluate(raw,sha,options); validate_receipt(result,raw,sha,options)
    assert result['payload']['pipeline']==pipeline_id(options['protocol']['payload'])
