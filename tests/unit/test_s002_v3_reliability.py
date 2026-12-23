import pytest
from xtrust.domain.research_reliability import cohen_kappa, binary_item_analysis
from xtrust.domain.research_agreement import cronbach_alpha


def test_kappa_perfect():
    assert cohen_kappa(['a','b'],['a','b'])['kappa']==1


def test_kappa_negative():
    assert cohen_kappa(['a','b'],['b','a'])['kappa']==-1


def test_kappa_degenerate():
    with pytest.raises(ValueError): cohen_kappa(['a','a'],['a','a'])


def test_kappa_missing():
    with pytest.raises(ValueError): cohen_kappa(['a',''],['a','b'])


def test_kr20_alpha_equivalence():
    a=[[0,0,1],[1,1,0],[1,1,1],[0,0,0],[1,0,1]]
    r=binary_item_analysis(a)
    assert r['kr20']==pytest.approx(cronbach_alpha(a)['alpha'])
    assert r['difficulty']==pytest.approx([.6,.4,.6])


def test_constant_item():
    assert binary_item_analysis([[0,0],[0,1],[0,1]])['corrected_item_total']==[None,None]


def test_nonbinary():
    with pytest.raises(ValueError): binary_item_analysis([[0,2],[1,1],[0,0]])
