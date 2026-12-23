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
