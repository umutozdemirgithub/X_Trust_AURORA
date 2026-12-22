import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer, pipeline_id
from xtrust.domain.preprocessing_transforms import signed_log1p
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate, validate_receipt
from tests.unit.test_s002_capsule_cv import CapsuleCVTests as _Fixture

def test_clip_fit_only():
    t=build_transformer([0],[],{'outliers':'quantile_clip','scaling':'none'})
    t.fit(np.array([[0.],[10.],[20.]]))
    c=t.named_transformers_['numeric']['clip']
    np.testing.assert_allclose(t.transform([[1000.],[-1000.]]).ravel(),[19.8,.2])
    np.testing.assert_allclose(c.upper_,[19.8])

def test_signed_log():
    np.testing.assert_allclose(signed_log1p([-3,0,3]),[-np.log(4),0,np.log(4)])

def test_cv_binding():
    raw,sha,options=_Fixture().fixture()
    p=options['protocol']['payload']
    options['protocol']=draft_protocol(raw,sha,problem=p['problem'],method=p['method'],folds=len(p['folds']),metrics=p['metrics'],preprocessing={'outliers':'quantile_clip','transformation':'signed_log1p'})
    result=evaluate(raw,sha,options)
    validate_receipt(result,raw,sha,options)
    assert result['payload']['pipeline']==pipeline_id(options['protocol']['payload'])
    assert result['payload']['holdout_access']=='BLOCKED'
