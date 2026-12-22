import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer, pipeline_id
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate, validate_receipt
from tests.unit.test_s002_capsule_cv import CapsuleCVTests as Fixture

def test_squares_and_constant_removal():
    t=build_transformer([0,1],[],{'scaling':'none','engineering':'quadratic','selection':'variance_zero'},['a','b'])
    t.fit([[1,7],[2,7],[3,7]])
    np.testing.assert_allclose(t.transform([[4,99]]),[[4,16]])
    assert t.named_steps['selection'].get_support().tolist()==[True,True,False,False]

def test_cv_binding():
    raw,sha,options=Fixture().fixture(); p=options['protocol']['payload']
    options['protocol']=draft_protocol(raw,sha,problem=p['problem'],method=p['method'],folds=len(p['folds']),metrics=p['metrics'],preprocessing={'engineering':'quadratic','selection':'variance_zero'})
    result=evaluate(raw,sha,options); validate_receipt(result,raw,sha,options)
    assert result['payload']['pipeline']==pipeline_id(options['protocol']['payload'])

def test_reject_categorical_only():
    with pytest.raises(ValueError): build_transformer([], [0], {'engineering':'quadratic'})
