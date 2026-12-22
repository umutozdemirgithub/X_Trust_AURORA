import pytest
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate, validate_receipt
from xtrust.domain.preprocessing import pipeline_id, normalize_policy
from xtrust.domain.artifacts import canonical_json, digest
from tests.unit.test_s002_capsule_cv import CapsuleCVTests as _Fixture

def test_custom_cv_receipt():
    raw,sha,options=_Fixture().fixture()
    p=options['protocol']['payload']
    options['protocol']=draft_protocol(raw,sha,problem=p['problem'],method=p['method'],folds=len(p['folds']),metrics=p['metrics'],preprocessing={'scaling':'robust','numeric_imputation':'mean'})
    result=evaluate(raw,sha,options)
    validate_receipt(result,raw,sha,options)
    assert result['payload']['pipeline']==pipeline_id(options['protocol']['payload'])
    assert result['payload']['holdout_access']=='BLOCKED'
    result['payload']['pipeline']=pipeline_id({})
    result['sha256']=digest(canonical_json(result['payload']))
    with pytest.raises(ValueError): validate_receipt(result,raw,sha,options)

def test_default_receipt_compatibility():
    raw,sha,options=_Fixture().fixture()
    p=options['protocol']['payload']
    assert draft_protocol(raw,sha,problem=p['problem'],method=p['method'],folds=len(p['folds']),metrics=p['metrics'],preprocessing=normalize_policy(None))==options['protocol']

@pytest.mark.parametrize('policy',[{'scaling':'bad'},{'unknown':True},{'scaling':[]}])
def test_invalid_policy(policy):
    with pytest.raises(ValueError): normalize_policy(policy)
