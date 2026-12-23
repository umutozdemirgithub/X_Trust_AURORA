import numpy as np
import pytest
from xtrust.domain.research_agreement import bland_altman, cronbach_alpha


def test_bland_altman_reference():
    r = bland_altman([[2,1],[4,2],[6,3],[8,4]])
    assert r['bias'] == 2.5
    assert r['sd_difference'] == pytest.approx(np.sqrt(5/3))
    assert r['limits_of_agreement'] == pytest.approx([2.5-1.95996398454*np.sqrt(5/3),2.5+1.95996398454*np.sqrt(5/3)])
    assert r['pair_means'] == [1.5,3,4.5,6]


def test_agreement_direction():
    a = [[1,2],[2,4],[3,6]]
    assert bland_altman(a)['bias'] == -bland_altman(np.array(a)[:,::-1])['bias']


def test_alpha_perfect():
    assert cronbach_alpha([[1,1],[2,2],[3,3]])['alpha'] == pytest.approx(1)


def test_alpha_negative_not_clipped():
    assert cronbach_alpha([[1,4],[2,2],[4,1]])['alpha'] < 0

@pytest.mark.parametrize('a', [[[1,2],[2,3]], [[1,2],[2,float('nan')],[3,4]], [[1],[2],[3]]])
def test_invalid(a):
    with pytest.raises(ValueError): bland_altman(a)
    with pytest.raises(ValueError): cronbach_alpha(a)


def test_constant_total():
    with pytest.raises(ValueError): cronbach_alpha([[1,3],[2,2],[3,1]])
