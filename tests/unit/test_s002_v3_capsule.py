import pytest
from xtrust.domain import research_capsule as c
from xtrust.domain.research_planner import plan
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind

@pytest.fixture
def capsule(monkeypatch):
    data=Dataset(('a','b'), ((1,2),(2,4),(3,6),(4,8)), (Role.FEATURE,Role.TARGET))
    monkeypatch.setattr(c,'decode_capsule',lambda raw,expected:(data,(Kind.INTEGER,Kind.INTEGER),{'dataset_hash':'b'*64,'split_hash':'c'*64}))
    return 'a'*64

def test_projection(capsule):
    p=plan('association',capsule,{'method':'pearson'})
    r=c.run_training_analysis(b'',capsule,p,{'x':'a','y':'b'})
    assert r['payload']['result']['statistic']==pytest.approx(1)
    assert not r['payload']['authorization']

def test_wrong_snapshot(capsule):
    with pytest.raises(ValueError): c.run_training_analysis(b'',capsule,plan('association','d'*64,{}),{'x':'a','y':'b'})

def test_override(capsule):
    with pytest.raises(ValueError): c.run_training_analysis(b'',capsule,plan('association',capsule,{'x':[1,2,3]}),{'x':'a','y':'b'})

def test_confirmatory(capsule):
    with pytest.raises(PermissionError): c.run_training_analysis(b'',capsule,plan('association',capsule,{},mode='confirmatory',hypothesis='H1'),{'x':'a','y':'b'})

@pytest.fixture
def real_capsule():
    from xtrust.domain.train_capsule import create_capsule
    from xtrust.domain.split_generation import generate_split
    data=Dataset(('x','y','secret'),tuple((i,2*i+(i%7),'private'+str(i)) for i in range(100)),(Role.FEATURE,Role.TARGET,Role.ID))
    kinds=(Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
    return create_capsule(data,kinds,generate_split(data,kinds,method='random'))

def test_real_regression(real_capsule):
    raw,sha=real_capsule
    r=c.run_training_analysis(raw,sha,plan('linear_regression',sha,{}),{'rows':['x'],'target':'y'})
    assert r['payload']['result']['coefficients'][1]==pytest.approx(2,abs=.1)
    assert b'private' not in raw

def test_real_integrity(real_capsule):
    raw,sha=real_capsule
    with pytest.raises(ValueError): c.run_training_analysis(raw+b' ',sha,plan('association',sha,{}),{'x':'x','y':'y'})

def test_real_role(real_capsule):
    raw,sha=real_capsule
    with pytest.raises(PermissionError): c.run_training_analysis(raw,sha,plan('linear_regression',sha,{}),{'rows':['y'],'target':'x'})

def test_real_order(real_capsule):
    raw,sha=real_capsule
    with pytest.raises(PermissionError): c.run_training_analysis(raw,sha,plan('spectral_profile',sha,{'sampling_hz':1}),{'values':'x'})
