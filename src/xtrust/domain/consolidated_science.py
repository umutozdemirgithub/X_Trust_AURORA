"""Bounded qualification kernels. No production data authorization."""
import numpy as np
from scipy import stats, signal
from itertools import combinations
from .scientific_inference import _sample, adjust_pvalues
from .advanced_science import _matrix


def dunn(groups):
    if not isinstance(groups,(list,tuple)) or not 3 <= len(groups) <= 16:
        raise ValueError('3–16 independent groups required')
    g=[_sample(v) for v in groups]; n=sum(map(len,g))
    if n>10000: raise ValueError('Budget exceeded')
    x=np.concatenate(g); ranks=stats.rankdata(x)
    _,counts=np.unique(x,return_counts=True)
    variance=n*(n+1)/12 - sum(float(t)**3-t for t in counts)/(12*(n-1))
    if variance<=0: raise ValueError('All tied')
    means=[r.mean() for r in np.split(ranks,np.cumsum(list(map(len,g)))[:-1])]
    out=[]
    for i,j in combinations(range(len(g)),2):
        z=(means[i]-means[j])/np.sqrt(variance*(1/len(g[i])+1/len(g[j])))
        out.append(dict(i=i,j=j,z=float(z),p=float(2*stats.norm.sf(abs(z)))))
    for row,p in zip(out,adjust_pvalues([r['p'] for r in out],'holm')['adjusted']): row['adjusted_p']=p
    return out


def paired_t_power(n,effect,alpha=.05):
    if type(n) is not int or not 2<=n<=100000 or not np.isfinite(effect) or abs(effect)>10 or not 0<alpha<1: raise ValueError('Invalid design')
    critical=stats.t.ppf(1-alpha/2,n-1); nc=effect*np.sqrt(n)
    return float(stats.nct.cdf(-critical,n-1,nc)+stats.nct.sf(critical,n-1,nc))


def histogram_mi(rows,bins=8):
    x=_matrix(rows)
    if x.shape[1]!=2 or type(bins) is not int or not 2<=bins<=32 or np.any(np.ptp(x,axis=0)==0): raise ValueError('Two nonconstant features required')
    h=np.histogram2d(x[:,0],x[:,1],bins=bins)[0]; p=h/h.sum(); q=p.sum(axis=1)[:,None]*p.sum(axis=0)[None,:]; mask=p>0
    return float(max(0,np.sum(p[mask]*np.log(p[mask]/q[mask]))))


def trend(values):
    x=_sample(values)
    if len(x)>10000: raise ValueError('Budget exceeded')
    r=stats.linregress(np.arange(len(x)),x)
    return dict(slope=float(r.slope),intercept=float(r.intercept),assumption='Uniform spacing; descriptive only')


def synthetic_preview(method):
    if method=='Dunn': return {'method':method,'result':str(dunn([[1,2,3],[4,5,6],[7,8,9]])),'note':'Synthetic only; Holm adjusted'}
    if method=='Power': return {'method':method,'result':str(paired_t_power(30,.5)),'note':'Paired t; standardized difference; alpha=.05'}
    if method=='Mutual information': return {'method':method,'result':str(histogram_mi([[i,i] for i in range(32)])),'note':'Histogram estimator; nats; bin dependent'}
    if method=='Trend': return {'method':method,'result':str(trend([1,3,5,7])),'note':'Synthetic descriptive trend'}
    from .closure_diagnostics import METHODS as DIAG, preview as diag_preview
    if method in DIAG: return diag_preview(method)
    from .closure_multivariate import METHODS as MULTI, preview as multi_preview
    if method in MULTI: return multi_preview(method)
    from .closure_operations import METHODS as OPERATIONS, preview as operations_preview
    if method in OPERATIONS: return operations_preview(method)
    from .closure_governance import METHODS as GOVERNANCE, preview as governance_preview
    if method in GOVERNANCE: return governance_preview(method)
    from .closure_expanded import METHODS as EXPANDED, preview as expanded_preview
    if method in EXPANDED: return expanded_preview(method)
    from .closure_quality import METHODS as QUALITY_METHODS, preview
    if method in QUALITY_METHODS: return preview(method)
    from .closure_hub import METHODS, synthetic_hub
    if method in METHODS: return synthetic_hub(method)
    from .closure_science import synthetic_extra
    return synthetic_extra(method)
