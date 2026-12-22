"""Acceptance-oriented causal temporal tests; no access to sealed holdouts."""
import numpy as np
import pytest
from xtrust.domain.temporal_features import validate_temporal,fold_temporal_matrix
from xtrust.domain.preprocessing import normalize_policy, pipeline_id

SPEC={'features':['x'],'lags':[1,2,3],'windows':[2,3],'horizon':1}

@pytest.mark.parametrize('invalid',[
    {'features':['x'],'lags':[0],'windows':[2],'horizon':1},
    {'features':['x'],'lags':[1],'windows':[2],'horizon':2},
    {'features':['x'],'lags':[1,1],'windows':[2],'horizon':1},
    {'features':['x'],'lags':[1],'windows':[],'horizon':1},
    {'features':['x'],'lags':[1],'windows':[2],'horizon':True},
    {'features':['x'],'lags':[1],'windows':[2],'horizon':1,'leak':True},
])
def test_invalid(invalid):
    with pytest.raises(ValueError): validate_temporal(invalid)

def test_train_only_no_validation_feedback():
    x=np.array([[1.],[2.],[3.],[4.],[500.],[600.]],dtype=object)
    z=fold_temporal_matrix(x,train=[0,1,2,3],evaluation=[4,5],feature_names=['x'],spec=SPEC,times=list(range(6)))
    assert z['train'][2,1]==2 and z['train'][3,1]==3
    assert z['evaluation'][0,1] == z['evaluation'][1,1] == 4
    assert z['evaluation'][0,4] == z['evaluation'][1,4] == 3.5
    x[4,0]=-100000
    zz=fold_temporal_matrix(x,train=[0,1,2,3],evaluation=[4,5],feature_names=['x'],spec=SPEC,times=list(range(6)))
    np.testing.assert_array_equal(z['evaluation'][:,1:],zz['evaluation'][:,1:])

def test_group_isolation_and_order():
    x=np.array([[1],[99],[2],[100],[3],[101]],dtype=object)
    z=fold_temporal_matrix(x,train=[0,1,2,3],evaluation=[4,5],feature_names=['x'],spec=SPEC,times=list(range(6)),groups=['a','b']*3)
    assert z['evaluation'][0,1]==2
    assert z['evaluation'][1,1]==100
    with pytest.raises(PermissionError):
        fold_temporal_matrix(x,train=[2,3],evaluation=[0,1],feature_names=['x'],spec=SPEC,times=list(range(6)),groups=['a','b']*3)

def test_horizon_staleness():
    policy={'features':['x'],'lags':[3],'windows':[2],'horizon':3}
    x=np.arange(10,dtype=float).reshape(-1,1)
    z=fold_temporal_matrix(x,train=list(range(7)),evaluation=[7,8,9],feature_names=['x'],spec=policy,times=list(range(10)))
    assert z['train'][6,1]==3
    assert z['evaluation'][0,1] == z['evaluation'][2,1] == 4
    assert z['evaluation'][0,2] == 3.5  # observations at offsets 3,4

def test_policy_bound_and_default_untouched():
    normal=normalize_policy({'temporal':SPEC})
    assert normal['temporal']['lags']==[1,2,3]
    assert pipeline_id({'preprocessing':normal})!=pipeline_id({})
    assert normalize_policy(None).get('temporal') is None

def test_overlap_and_names_blocked():
    x=np.arange(10).reshape(-1,1)
    with pytest.raises(ValueError):
        fold_temporal_matrix(x,train=[0,1,2],evaluation=[2,3],feature_names=['x'],spec=SPEC,times=list(range(10)))
    with pytest.raises(ValueError):
        fold_temporal_matrix(x,train=[0,1,2],evaluation=[3,4],feature_names=['z'],spec=SPEC,times=list(range(10)))
