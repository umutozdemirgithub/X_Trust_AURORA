import pytest
from xtrust.domain.research_prereg import freeze, verify
from xtrust.domain.research_audit import ResearchJournal
from xtrust.domain.research_planner import plan

@pytest.fixture
def setup(tmp_path):
    j=ResearchJournal(tmp_path/'journal.db')
    p=plan('association','a'*64,{},mode='confirmatory',hypothesis='H1')
    b={'x':'x','y':'y'}
    return j,p,b

def test_freeze(setup):
    j,p,b=setup
    r=freeze(j,p,b,alpha=.05,minimum_n=30,statement='H1')
    assert verify(j,r,p,b,30)=={'preregistration_verified':True,'authorization':False}
    assert j.verify_anchor(r['anchor'])==r['anchor']
    with pytest.raises(ValueError): verify(j,r,p,b,29)
    with pytest.raises(ValueError): verify(j,r,p,{'x':'z','y':'y'},30)
    r['record']['alpha']=.1
    with pytest.raises(ValueError): verify(j,r,p,b,30)

@pytest.mark.parametrize('alpha',[0,1,float('nan'),True,-.1])
def test_invalid_alpha(setup,alpha):
    j,p,b=setup
    with pytest.raises(ValueError): freeze(j,p,b,alpha=alpha,minimum_n=30,statement='H1')

def test_anchor(setup):
    j,p,b=setup
    r=freeze(j,p,b,alpha=.05,minimum_n=30,statement='H1')
    j.append({'status':'later'})
    with pytest.raises(ValueError): j.verify_anchor(r['anchor'])
    assert verify(j,r,p,b,30)['preregistration_verified']
