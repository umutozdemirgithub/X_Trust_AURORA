"""Bounded diagnostic kernels; explicit complete-case inputs, no implicit deletion."""
import numpy as np
from scipy import stats
from .research_quality import _vector


def variance_inflation(rows):
    x=np.asarray(rows,dtype=float)
    if x.ndim!=2 or not 2<=x.shape[1]<=64 or x.shape[0]<=x.shape[1] or not np.isfinite(x).all():
        raise ValueError('Expected finite matrix with more observations than features')
    s=x.std(axis=0)
    if np.any(s==0): raise ValueError('Constant feature')
    z=(x-x.mean(axis=0))/s
    singular=np.linalg.svd(z,compute_uv=False)
    if singular[-1]<=singular[0]*1e-12: raise ValueError('Rank deficient design')
    vif=np.diag(np.linalg.inv(z.T@z/z.shape[0]))
    return dict(vif=vif.tolist(),tolerance=(1/vif).tolist(),condition_indices=(singular[0]/singular).tolist())


def residual_autocorrelation(residuals, lags=10, model_df=0):
    x=_vector(residuals,4)
    if type(lags) is not int or type(model_df) is not int or not 0<=model_df<lags< len(x) or lags>1000:
        raise ValueError('Invalid lags or model degrees of freedom')
    z=x-x.mean(); denom=float(z@z); raw=float(x@x)
    if denom<=0 or raw<=0: raise ValueError('Constant residuals')
    ac=np.array([z[k:]@z[:-k]/denom for k in range(1,lags+1)])
    q=float(len(x)*(len(x)+2)*np.sum(ac**2/(len(x)-np.arange(1,lags+1))))
    return dict(durbin_watson=float(np.diff(x)@np.diff(x)/raw),acf=ac.tolist(),ljung_box=q,df=lags-model_df,p_value=float(stats.chi2.sf(q,lags-model_df)),limitations=['Ordered equally spaced residuals; asymptotic Ljung-Box inference'])


def one_way_anova(groups):
    if not isinstance(groups,list) or not 2<=len(groups)<=100: raise ValueError('Expected 2–100 groups')
    xs=[_vector(g,2) for g in groups]; n=sum(map(len,xs)); mean=sum(x.sum() for x in xs)/n
    between=float(sum(len(x)*(x.mean()-mean)**2 for x in xs)); within=float(sum(np.sum((x-x.mean())**2) for x in xs))
    if within<=0: raise ValueError('Zero within-group variance')
    a=len(xs)-1; b=n-len(xs); f=(between/a)/(within/b)
    return dict(f=f,p_value=float(stats.f.sf(f,a,b)),df_between=a,df_within=b,eta_squared=between/(between+within),omega_squared=(between-a*within/b)/(between+within+within/b),limitations=['Independent groups, normal errors and equal variances assumed'])
