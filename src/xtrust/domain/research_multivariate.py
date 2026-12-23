"""Bounded exploratory multivariate kernels; no holdout or causal claims."""
import numpy as np
from scipy import stats


def _matrix(rows):
    x=np.asarray(rows,dtype=float)
    if x.ndim!=2 or not 3<=len(x)<=100000 or not 2<=x.shape[1]<=64 or not np.isfinite(x).all():
        raise ValueError('Invalid numeric matrix')
    return x


def principal_components(rows, components=2, standardize=True):
    x=_matrix(rows)
    if type(components) is not int or not 1<=components<=min(x.shape[1],len(x)-1) or type(standardize) is not bool:
        raise ValueError('Invalid PCA configuration')
    x=x-x.mean(axis=0)
    if standardize:
        s=x.std(axis=0,ddof=1)
        if np.any(s==0): raise ValueError('Constant feature')
        x=x/s
    _,s,v=np.linalg.svd(x,full_matrices=False)
    variance=s*s/(len(x)-1)
    if variance.sum()==0: raise ValueError('Zero variance')
    loadings=v[:components].copy()
    for row in loadings:
        if row[np.argmax(abs(row))]<0: row*=-1
    return dict(eigenvalues=variance.tolist(), explained_ratio=(variance/variance.sum()).tolist(), components=loadings.tolist(), limitations=['Exploratory training-only PCA; component signs arbitrary'])


def factorability(rows):
    x=_matrix(rows)
    if len(x)<=x.shape[1] or np.any(x.std(axis=0)==0): raise ValueError('Insufficient rank or constant feature')
    r=np.corrcoef(x,rowvar=False)
    sign,logdet=np.linalg.slogdet(r)
    if sign<=0 or np.linalg.cond(r)>1e10: raise ValueError('Singular correlation')
    inv=np.linalg.inv(r); p=-inv/np.sqrt(np.outer(inv.diagonal(),inv.diagonal()))
    np.fill_diagonal(p,0); np.fill_diagonal(r,0)
    a=(r*r).sum(axis=0); b=(p*p).sum(axis=0)
    if np.any(a+b==0): raise ValueError('Undefined KMO')
    k=x.shape[1]; df=k*(k-1)//2; statistic=-(len(x)-1-(2*k+5)/6)*logdet
    return dict(kmo=float(a.sum()/(a+b).sum()), item_kmo=(a/(a+b)).tolist(), bartlett_statistic=float(statistic), df=df,p_value=float(stats.chi2.sf(statistic,df)),limitations=['Bartlett approximation assumes independent multivariate normal observations'])


def random_effects_meta(effects, standard_errors, confidence=.95):
    y=np.asarray(effects,dtype=float); se=np.asarray(standard_errors,dtype=float)
    if y.ndim!=1 or y.shape!=se.shape or not 2<=len(y)<=10000 or not np.isfinite(y).all() or not np.isfinite(se).all() or np.any(se<=0) or not 0<confidence<1: raise ValueError('Invalid study estimates')
    w=1/se**2; mu=np.average(y,weights=w); q=np.sum(w*(y-mu)**2); df=len(y)-1
    c=w.sum()-np.sum(w*w)/w.sum(); tau=max(0.,(q-df)/c)
    wr=1/(se**2+tau); mean=np.average(y,weights=wr); err=np.sqrt(1/wr.sum()); z=stats.norm.ppf((1+confidence)/2)
    vals=[mean,err,tau,q]
    if not np.isfinite(vals).all(): raise ValueError('Numerically unstable estimates')
    return dict(effect=float(mean),standard_error=float(err),tau_squared=float(tau),q=float(q),i_squared=float(max(0,1-df/q)) if q>0 else 0.,ci=[float(mean-z*err),float(mean+z*err)],limitations=['DerSimonian–Laird heterogeneity; normal approximation; independent study estimates'])
