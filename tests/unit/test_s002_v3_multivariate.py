import numpy as np
import pytest
from xtrust.domain.research_multivariate import principal_components, factorability, random_effects_meta
from xtrust.domain.research_planner import METHODS

@pytest.mark.parametrize('standardize',[True,False])
def test_pca(standardize):
    x=np.random.default_rng(42).normal(size=(100,4))*[1,2,3,4]
    r=principal_components(x,3,standardize)
    cov=np.corrcoef(x,rowvar=False) if standardize else np.cov(x,rowvar=False)
    np.testing.assert_allclose(r['eigenvalues'],np.linalg.eigvalsh(cov)[::-1])
    np.testing.assert_allclose(np.array(r['components'])@np.array(r['components']).T,np.eye(3),atol=1e-12)

def test_factorability():
    x=np.random.default_rng(7).normal(size=(100,4)); x[:,1]+=x[:,0]
    r=factorability(x)
    assert 0<=r['kmo']<=1 and r['df']==6 and 0<=r['p_value']<=1
    with pytest.raises(ValueError): factorability(np.ones((20,3)))

def test_meta():
    r=random_effects_meta([1,1,1],[.2,.2,.2]); assert r['tau_squared']==0 and r['effect']==pytest.approx(1)
    assert r['standard_error']==pytest.approx(.2/np.sqrt(3))
    assert random_effects_meta([0,1,2],[.1,.1,.1])['tau_squared']>0
    with pytest.raises(ValueError): random_effects_meta([1,2],[0,1])

def test_registry():
    assert {'principal_components','factorability','random_effects_meta'}<=set(METHODS)
