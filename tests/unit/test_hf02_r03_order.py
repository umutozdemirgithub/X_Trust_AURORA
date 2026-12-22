import numpy as np
import pytest
from xtrust.domain.preprocessing import build_transformer, pipeline_id, normalize_policy
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate, validate_receipt
from tests.unit.test_s002_capsule_cv import CapsuleCVTests as _Fixture

P = {'outliers':'quantile_clip','transformation':'signed_log1p','scaling':'none'}

def test_order_changes_fit_and_identity():
    x=np.array([[0.],[1.],[100.]])
    a=build_transformer([0],[],P)
    b=build_transformer([0],[],{**P,'numeric_order':'transform_clip_scale'})
    assert not np.allclose(a.fit_transform(x),b.fit_transform(x))
    assert pipeline_id({'preprocessing':P}) != pipeline_id({'preprocessing':{**P,'numeric_order':'transform_clip_scale'}})
    assert normalize_policy({'numeric_order':'clip_transform_scale'}) == normalize_policy(None)
    clip=b.named_transformers_['numeric']['clip']; upper=clip.upper_.copy()
    b.transform([[1e9]])
    np.testing.assert_array_equal(clip.upper_,upper)

def test_invalid_order():
    with pytest.raises(ValueError): normalize_policy({'numeric_order':'scale_impute'})

def test_order_cv_receipt():
    raw,sha,options=_Fixture().fixture(); p=options['protocol']['payload']
    options['protocol']=draft_protocol(raw,sha,problem=p['problem'],method=p['method'],folds=len(p['folds']),metrics=p['metrics'],preprocessing={**P,'numeric_order':'transform_clip_scale'})
    result=evaluate(raw,sha,options); validate_receipt(result,raw,sha,options)
    assert result['payload']['pipeline']==pipeline_id(options['protocol']['payload'])
