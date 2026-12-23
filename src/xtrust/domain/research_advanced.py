"""Bounded exploratory statistical kernels with explicit assumptions."""
import numpy as np
from scipy import stats
from .research_quality import _vector


def _matrix(rows):
    x=np.asarray(rows,float)
    if x.ndim!=2 or not 2<=x.shape[0]<=100000 or not 1<=x.shape[1]<=64 or not np.isfinite(x).all():
        raise ValueError('Invalid finite matrix')
    return x


def descriptive_profile(values):
    x=_vector(values,3)
    return dict(n=len(x),mean=float(x.mean()),median=float(np.median(x)),sd=float(x.std(ddof=1)),quantiles=np.quantile(x,[0,.25,.5,.75,1]).tolist())


def bootstrap_mean(values, replicates=2000, seed=42, confidence=.95):
    x=_vector(values,3)
    if type(replicates) is not int or not 100<=replicates<=10000 or replicates*len(x)>20000000 or not 0<confidence<1: raise ValueError('Invalid bootstrap budget')
    rng=np.random.default_rng(seed)
    draws=np.array([rng.choice(x,len(x),replace=True).mean() for _ in range(replicates)])
    return dict(estimate=float(x.mean()),ci=np.quantile(draws,[(1-confidence)/2,(1+confidence)/2]).tolist(),seed=seed,replicates=replicates,limitations=['IID percentile bootstrap; not valid for dependent observations'])


def permutation_mean(first, second, replicates=2000, seed=42):
    a,b=_vector(first,2),_vector(second,2); x=np.r_[a,b]
    if type(replicates) is not int or not 100<=replicates<=10000 or len(x)*replicates>20000000: raise ValueError('Invalid permutation budget')
    rng=np.random.default_rng(seed); d=float(a.mean()-b.mean()); count=0
    for _ in range(replicates):
        z=rng.permutation(x); count+=abs(z[:len(a)].mean()-z[len(a):].mean())>=abs(d)-1e-12
    return dict(difference=d,p_value=float((count+1)/(replicates+1)),seed=seed,replicates=replicates,limitations=['Exchangeability under the null required'])


def regression_influence(rows,target):
    x=_matrix(rows); y=_vector(target,3); a=np.column_stack([np.ones(len(x)),x]); p=a.shape[1]
    if len(y)!=len(x) or len(x)<=p or np.linalg.matrix_rank(a)!=p: raise ValueError('Unidentified regression')
    q,r=np.linalg.qr(a); h=np.sum(q*q,axis=1); e=y-a@np.linalg.solve(r,q.T@y); mse=float(e@e/(len(x)-p))
    if mse<=np.finfo(float).eps*float(y@y) or np.any(h>=1-1e-12): raise ValueError('Degenerate influence')
    return dict(leverage=h.tolist(),cooks_distance=(e**2*h/(p*mse*(1-h)**2)).tolist(),studentized_internal=(e/np.sqrt(mse*(1-h))).tolist(),limitations=['OLS influence is diagnostic, not an automatic deletion rule'])


def ridge_regression(rows,target,penalty=1.):
    x=_matrix(rows); y=_vector(target,3)
    if len(x)!=len(y) or not np.isfinite(penalty) or penalty<=0: raise ValueError('Invalid ridge inputs')
    s=x.std(0)
    if np.any(s==0): raise ValueError('Constant feature')
    z=(x-x.mean(0))/s; beta=np.linalg.solve(z.T@z+penalty*np.eye(z.shape[1]),z.T@(y-y.mean()))/s
    intercept=float(y.mean()-x.mean(0)@beta)
    return dict(coefficients=beta.tolist(),intercept=intercept,penalty=penalty,training_rmse=float(np.sqrt(np.mean((y-intercept-x@beta)**2))),limitations=['Training fit only; penalty selection requires fold-local validation'])


def weibull_lifetime(values,confidence=.95):
    x=_vector(values,5)
    if np.any(x<=0) or np.ptp(x)==0 or not 0<confidence<1: raise ValueError('Positive variable lifetimes required')
    shape,_,scale=stats.weibull_min.fit(x,floc=0)
    return dict(shape=float(shape),scale=float(scale),mean_lifetime=float(stats.weibull_min.mean(shape,scale=scale)),central_predictive_interval=stats.weibull_min.ppf([(1-confidence)/2,(1+confidence)/2],shape,scale=scale).tolist(),limitations=['Uncensored IID lifetimes; predictive quantiles are not parameter confidence intervals'])


def exploratory_factor_analysis(rows,factors=2):
    from sklearn.decomposition import FactorAnalysis
    x=_matrix(rows); s=x.std(0)
    if type(factors) is not int or not 1<=factors<x.shape[1] or len(x)<=x.shape[1] or np.any(s==0): raise ValueError('Invalid factor design')
    model=FactorAnalysis(n_components=factors,random_state=42,max_iter=1000).fit((x-x.mean(0))/s)
    if model.n_iter_>=1000: raise ValueError('Factor model did not converge')
    return dict(loadings=model.components_.T.tolist(),uniqueness=model.noise_variance_.tolist(),iterations=int(model.n_iter_),limitations=['Gaussian unrotated exploratory factor model; not CFA or SEM'])


def cluster_profile(rows,clusters=3,seed=42):
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    x=_matrix(rows); s=x.std(0)
    if type(clusters) is not int or not 2<=clusters<min(len(x),51) or np.any(s==0): raise ValueError('Invalid clustering design')
    z=(x-x.mean(0))/s; m=KMeans(n_clusters=clusters,n_init=10,random_state=seed).fit(z)
    if len(set(m.labels_))!=clusters: raise ValueError('Degenerate clusters')
    return dict(centers=(m.cluster_centers_*s+x.mean(0)).tolist(),sizes=np.bincount(m.labels_,minlength=clusters).tolist(),silhouette=float(silhouette_score(z,m.labels_,sample_size=min(len(x),2000),random_state=seed)),limitations=['Exploratory training clustering; no external validation'])
