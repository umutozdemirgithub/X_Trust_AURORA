import pytest
from xtrust.domain.research_design import independent_t_power, independent_t_sample_size

def test_reference_design():
    result=independent_t_sample_size(.5)
    assert result['n_per_group']==64
    assert independent_t_power(63,.5)<.8<=result['power']

def test_null_power():
    assert independent_t_power(30,0)==pytest.approx(.05)

@pytest.mark.parametrize('n,e,a',[(1,.5,.05),(20,float('nan'),.05),(20,.5,0)])
def test_invalid(n,e,a):
    with pytest.raises(ValueError): independent_t_power(n,e,a)


def test_logrank_hand_calculation():
    from xtrust.domain.research_survival import logrank_two_sample
    import pytest
    r = logrank_two_sample([1,2,3,4], [1,1,1,0], [1,1,0,0])
    assert r['observed_group1'] == 2
    assert r['expected_group1'] == pytest.approx(5/6)
    assert r['variance'] == pytest.approx(1/4+2/9)
    assert r['statistic'] == pytest.approx(49/17)


def test_logrank_ties_and_swap():
    from xtrust.domain.research_survival import logrank_two_sample
    import pytest
    a = logrank_two_sample([1,1,2,3], [1,1,1,0], [1,0,1,0])
    b = logrank_two_sample([1,1,2,3], [1,1,1,0], [0,1,0,1])
    assert a['statistic'] == pytest.approx(b['statistic'])
    assert a['variance'] == pytest.approx(1/3+1/4)


def test_logrank_unestimable():
    from xtrust.domain.research_survival import logrank_two_sample
    import pytest
    with pytest.raises(ValueError):
        logrank_two_sample([1,2], [0,0], [0,1])
    with pytest.raises(ValueError):
        logrank_two_sample([1,2], [1,1], [0,0])
