import pytest
from xtrust.domain.preprocessing import preview_feature
from tests.unit.test_s002_capsule_cv import CapsuleCVTests

def test_preview_standard():
    raw,sha,_=CapsuleCVTests().fixture()
    p=preview_feature(raw,sha,'x')
    assert p['after']['mean']==pytest.approx(0,abs=1e-12)
    assert p['after']['std']==pytest.approx(1)
    assert p['holdout_access']=='BLOCKED' and not p['gate_approval']

def test_preview_override():
    raw,sha,_=CapsuleCVTests().fixture()
    p=preview_feature(raw,sha,'x',{'columns':{'x':{'scaling':'minmax'}}})
    assert p['after']['min']==pytest.approx(0)
    assert p['after']['max']==pytest.approx(1)

@pytest.mark.parametrize('name',['y','cat','unknown'])
def test_preview_reject(name):
    raw,sha,_=CapsuleCVTests().fixture()
    with pytest.raises(ValueError): preview_feature(raw,sha,name)

def test_preview_integrity():
    raw,sha,_=CapsuleCVTests().fixture()
    with pytest.raises(ValueError): preview_feature(raw+b' ',sha,'x')

@pytest.mark.parametrize('policy',[None,{'scaling':'minmax'}])
def test_histogram_counts(policy):
    raw,sha,_=CapsuleCVTests().fixture()
    p=preview_feature(raw,sha,'x',policy)
    for stage in ('before','after'):
        points=p['histograms'][stage]
        assert sum(v['y'] for v in points)==p[stage]['count']
        assert all(v['y']>=0 for v in points)
        assert len(points)<=20
