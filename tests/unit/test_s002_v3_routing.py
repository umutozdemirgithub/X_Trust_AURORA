import pytest
from xtrust.domain.research_routing import inventory, run_design
from xtrust.domain.research_planner import METHODS, _hash, plan
from xtrust.domain.research_capsule import run_training_analysis
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.train_capsule import create_capsule
from xtrust.domain.split_generation import generate_split

def test_inventory():
    routes=inventory()
    assert set(routes)==set(METHODS)
    assert 'unsupported' not in routes.values()
    assert routes['adjust_pvalues']=='derived_results_required'

def test_design():
    r=run_design('independent_t_power',dict(n_per_group=30,effect=.5))
    assert r['sha256']==_hash(r['payload'])
    assert not r['payload']['authorization']
    with pytest.raises(ValueError): run_design('association',{})

def test_binary_real():
    d=Dataset(('x','y'),tuple((i,i%2) for i in range(100)),(Role.FEATURE,Role.TARGET))
    k=(Kind.INTEGER,Kind.INTEGER)
    raw,h=create_capsule(d,k,generate_split(d,k,method='random'))
    r=run_training_analysis(raw,h,plan('beta_binomial_posterior',h,{}),{'binary':'y'})
    assert 0<r['payload']['result']['mean']<1
    with pytest.raises(ValueError): run_training_analysis(raw,h,plan('beta_binomial_posterior',h,{'successes':1}),{'binary':'y'})


def test_verified_family(tmp_path):
    from xtrust.domain.research_audit import ResearchJournal
    from xtrust.domain.research_workflow import execute
    from xtrust.domain.research_routing import adjust_verified_family
    d=Dataset(('x','y','z'),tuple((i,i%7,i%11) for i in range(100)),(Role.FEATURE,Role.TARGET,Role.FEATURE))
    k=(Kind.INTEGER,)*3
    raw,h=create_capsule(d,k,generate_split(d,k,method='random'))
    journal=ResearchJournal(tmp_path/'audit.db')
    runs=[execute(journal,raw,h,plan('association',h,{}),{'x':c,'y':'y'}) for c in ('x','z')]
    r=adjust_verified_family(journal,runs)
    assert r['sha256']==_hash(r['payload'])
    assert r['payload']['result']['family_size']==2
    with pytest.raises(ValueError): adjust_verified_family(journal,[runs[0],runs[0]])
    runs[0]['journal_anchor']='0'*64
    with pytest.raises(ValueError): adjust_verified_family(journal,runs)
