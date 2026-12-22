from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_capsule import create_capsule
from xtrust.domain.cv_preregistration import draft_protocol
from xtrust.domain.capsule_cv import evaluate,validate_receipt
import pytest

POLICY={'temporal':{'features':['x'],'lags':[2,3],'windows':[3], 'horizon':2}}

def fixture():
    data=Dataset(('x','observed_at','response'),tuple((i, 1000+i,3*i+(-1)**i*2) for i in range(96)),
                 (Role.FEATURE,Role.TIME,Role.TARGET))
    kinds=(Kind.INTEGER,Kind.INTEGER,Kind.INTEGER)
    raw,sha=create_capsule(data,kinds,generate_split(data,kinds,method='temporal'))
    return raw,sha

def test_temporal_protocol_and_real_cv():
    raw,sha=fixture()
    p=draft_protocol(raw,sha,problem='regression',method='walk_forward',folds=3,metrics=['rmse'],gap=1,preprocessing=POLICY)
    result=evaluate(raw,sha,{'protocol':p,'models':['ridge']})
    validate_receipt(result,raw,sha,{'protocol':p,'models':['ridge']})
    assert result['payload']['holdout_access']=='BLOCKED'
    assert len(result['payload']['scores'][0]['fold_scores'])==3
    assert result['payload']['pipeline'].startswith('fold_local_custom_v1:')

@pytest.mark.parametrize('method,gap,policy',[('kfold',0,POLICY),('walk_forward',0,POLICY),('walk_forward',1,{'temporal':{'features':['response'],'lags':[2],'windows':[2],'horizon':2}})])
def test_temporal_protocol_bad(method,gap,policy):
    raw,sha=fixture()
    with pytest.raises((ValueError,PermissionError)):
        draft_protocol(raw,sha,problem='regression',method=method,folds=3,metrics=['mae'],gap=gap,preprocessing=policy)
