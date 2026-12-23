import numpy as np
import pytest
from xtrust.domain.research_quality import individuals_moving_range, process_capability, haar_decomposition, combined_sum_uncertainty

def test_imr():
    r=individuals_moving_range([1,2,3,4]); assert r['center']==2.5; assert r['sigma_within']==pytest.approx(1/1.128); assert r['mr_ucl']==3.267

def test_capability():
    r=process_capability([1,2,3],-1,5); assert r['pp']==1; assert r['ppk']==1

def test_capability_constant():
    with pytest.raises(ValueError): process_capability([1,1,1],0,2)

def test_haar_energy():
    x=np.arange(16.); r=haar_decomposition(x,3); assert sum(np.sum(np.square(v)) for v in [r['approximation'],*r['details']])==pytest.approx(x@x)

def test_haar_constant():
    r=haar_decomposition([2]*8,3); assert all(np.allclose(d,0) for d in r['details'])

def test_haar_invalid():
    with pytest.raises(ValueError): haar_decomposition([1,2,3],1)

def test_uncertainty():
    assert combined_sum_uncertainty([1,2],[3,4])['standard_uncertainty']==5
    assert combined_sum_uncertainty([1,2],[3,4],[[1,1],[1,1]])['standard_uncertainty']==7

def test_invalid_correlation():
    with pytest.raises(ValueError): combined_sum_uncertainty([1,2],[3,4],[[1,2],[2,1]])
