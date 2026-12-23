import pytest
from xtrust.domain.research_planner import plan, run_fixture, ResearchPlan, METHODS

def test_registry_and_reproducibility():
    assert len(METHODS)>=25
    p=plan('association','a'*64,{'method':'pearson'})
    x={'x':[1,2,3,4],'y':[2,4,5,8]}
    assert run_fixture(p,x)==run_fixture(p,x)
    assert run_fixture(p,x)['authorization'] is False

def test_tampering_and_overlap():
    p=plan('association','a'*64,{'method':'pearson'})
    with pytest.raises(ValueError): run_fixture(ResearchPlan(p.manifest,'b'*64),{})
    with pytest.raises(ValueError): run_fixture(p,{'method':'kendall'})

def test_confirmatory_fails_closed():
    with pytest.raises(ValueError): plan('association','a'*64,{},mode='confirmatory')
    p=plan('association','a'*64,{},mode='confirmatory',hypothesis='H1')
    with pytest.raises(ValueError): run_fixture(p,{})
