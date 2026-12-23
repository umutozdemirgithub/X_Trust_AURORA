import pytest
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.schema import Kind
from xtrust.domain.train_capsule import create_capsule
from xtrust.domain.split_generation import generate_split
from xtrust.domain.research_capsule import run_training_analysis
from xtrust.domain.research_planner import plan

@pytest.fixture
def capsule():
    data=Dataset(('duration','event','group','rater','group3'),tuple((i+1,int(i%3!=0),i%2,int(i%4!=0),i%3) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.FEATURE,Role.FEATURE,Role.FEATURE))
    kinds=(Kind.INTEGER,)*5
    return create_capsule(data,kinds,generate_split(data,kinds,method='random'))

def test_logrank(capsule):
    raw,sha=capsule
    result=run_training_analysis(raw,sha,plan('logrank_two_sample',sha,{}),{'durations':'duration','events':'event','groups':'group'})
    assert 0<=result['payload']['result']['p_value']<=1

def test_duplicate(capsule):
    raw,sha=capsule
    with pytest.raises(ValueError):
        run_training_analysis(raw,sha,plan('logrank_two_sample',sha,{}),{'durations':'duration','events':'event','groups':'event'})

def test_kappa(capsule):
    raw,sha=capsule
    result=run_training_analysis(raw,sha,plan('cohen_kappa',sha,{}),{'first':'event','second':'rater'})
    assert -1<=result['payload']['result']['kappa']<=1

@pytest.mark.parametrize('method', ['two_sample_inference','rank_comparison','permutation_mean','rank_omnibus','one_way_anova','variance_diagnostics'])
def test_grouped(capsule,method):
    raw,sha=capsule
    result=run_training_analysis(raw,sha,plan(method,sha,{}),{'outcome':'duration','group':'group3' if method=='rank_omnibus' else 'group'})
    assert result['payload']['result']

@pytest.mark.parametrize('method',['categorical_association','paired_binary_test'])
def test_tables(capsule,method):
    raw,sha=capsule
    assert run_training_analysis(raw,sha,plan(method,sha,{}),{'first':'event','second':'rater'})['payload']['result']

def test_nominal(capsule):
    raw,sha=capsule
    assert 'alpha' in run_training_analysis(raw,sha,plan('nominal_krippendorff',sha,{}),{'ratings':['event','rater']})['payload']['result']

def test_override(capsule):
    raw,sha=capsule
    with pytest.raises(ValueError):
        run_training_analysis(raw,sha,plan('two_sample_inference',sha,{'first':[1,2]}),{'outcome':'duration','group':'group'})
