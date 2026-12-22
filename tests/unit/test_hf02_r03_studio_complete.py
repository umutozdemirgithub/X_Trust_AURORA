import pytest
from xtrust.domain.preprocessing_studio import validate_studio,advisor
from xtrust.domain.artifacts import canonical_json,digest

def test_validated_studio_audit_and_guidance():
    p=validate_studio({'selection':'embedded_regression','temporal':{'features':['x'],'lags':[2], 'windows':[3], 'horizon':2}},
        feature_names=['x','category'],numeric_features=['x'],problem='regression',split_method='temporal',cv_method='walk_forward',gap=1)
    assert len(p['stages'])==6 and p['generated_features']
    assert p['holdout_access']=='BLOCKED' and p['gate_approval'] is False
    assert digest(canonical_json({k:v for k,v in p.items() if k!='audit_sha256'}))==p['audit_sha256']
    assert advisor(p)['gate_approval'] is False

@pytest.mark.parametrize('policy,method,gap,problem',[({'selection':'f_classification_50'},'kfold',0,'regression'),
    ({'temporal':{'features':['x'],'lags':[2],'windows':[2],'horizon':2}},'kfold',1,'regression'),
    ({'temporal':{'features':['category'],'lags':[2],'windows':[2],'horizon':2}},'walk_forward',1,'regression'),
    ({'temporal':{'features':['x'],'lags':[2],'windows':[2],'horizon':2}},'walk_forward',0,'regression')])
def test_invalid_studio_configuration(policy,method,gap,problem):
    with pytest.raises((ValueError,PermissionError)):
        validate_studio(policy,feature_names=['x','category'],numeric_features=['x'],problem=problem,split_method='temporal',cv_method=method,gap=gap)
