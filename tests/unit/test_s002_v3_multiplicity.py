import pytest
from xtrust.domain.research_multiplicity import adjust_pvalues

@pytest.mark.parametrize('method,expected',[('bonferroni',[.12,.03,.09]),('holm',[.06,.03,.06]),('bh',[.04,.03,.04]),('by',[.04*11/6,.03*11/6,.04*11/6])])
def test_reference(method,expected):
    assert adjust_pvalues([.04,.01,.03],method)['adjusted']==pytest.approx(expected)

@pytest.mark.parametrize('p',[[],[-.1],[1.1],[float('nan')],[[.1]]])
def test_invalid(p):
    with pytest.raises(ValueError): adjust_pvalues(p)

def test_ties_and_boundaries():
    assert adjust_pvalues([1,0,.01,.01])['adjusted']==pytest.approx([1,0,.03,.03])
