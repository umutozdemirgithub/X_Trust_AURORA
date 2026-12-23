"""Bounded numerical research kernels. No dataset access or holdout authorization."""
import numpy as np
from scipy import stats
from .research_quality import _vector


def _paired(x,y):
    a,b=_vector(x,3),_vector(y,3)
    if a.shape!=b.shape: raise ValueError('Equal lengths required')
    return a,b


def association(x,y,method='pearson'):
    a,b=_paired(x,y)
    if np.ptp(a)==0 or np.ptp(b)==0: raise ValueError('Constant input')
    funcs={'pearson':stats.pearsonr,'spearman':stats.spearmanr,'kendall':stats.kendalltau}
    if method not in funcs: raise ValueError('Unknown method')
    r=funcs[method](a,b)
    return dict(method=method,statistic=float(r.statistic),p_value=float(r.pvalue),limitations=['Independent pairs assumed; association is not causation'])


def normality_screen(values):
    a=_vector(values,3)
    if len(a)>5000 or np.ptp(a)==0: raise ValueError('Shapiro requires 3–5000 nonconstant observations')
    r=stats.shapiro(a); ad=stats.anderson(a,dist='norm')
    return dict(shapiro={'statistic':float(r.statistic),'p_value':float(r.pvalue)},anderson={'statistic':float(ad.statistic),'critical_values':ad.critical_values.tolist(),'significance_percent':ad.significance_level.tolist()},skewness=float(stats.skew(a,bias=False)),limitations=['Non-rejection does not establish normality'])


def categorical_association(table,method='chi_square'):
    x=np.asarray(table,dtype=float)
    if x.ndim!=2 or min(x.shape)<2 or max(x.shape)>64 or not np.isfinite(x).all() or np.any(x<0) or np.any(x!=np.floor(x)) or np.any(x.sum(0)==0) or np.any(x.sum(1)==0): raise ValueError('Nonnegative integer contingency table with positive margins required')
    if method=='fisher':
        if x.shape!=(2,2): raise ValueError('Fisher requires 2x2 table')
        r=stats.fisher_exact(x.astype(int)); return dict(odds_ratio=float(r.statistic) if np.isfinite(r.statistic) else None,p_value=float(r.pvalue))
    if method!='chi_square': raise ValueError('Unknown method')
    r=stats.chi2_contingency(x,correction=False)
    return dict(statistic=float(r.statistic),p_value=float(r.pvalue),df=int(r.dof),cramers_v=float(np.sqrt(r.statistic/(x.sum()*min(x.shape[0]-1,x.shape[1]-1)))),expected=r.expected_freq.tolist(),warning='Sparse expected counts' if np.any(r.expected_freq<5) else None)


def paired_binary_test(table):
    x=np.asarray(table,dtype=float)
    if x.shape!=(2,2) or not np.isfinite(x).all() or np.any(x<0) or np.any(x!=np.floor(x)) or x.sum()==0: raise ValueError('Valid paired 2x2 counts required')
    b,c=int(x[0,1]),int(x[1,0]); n=b+c
    return dict(discordant=n,p_value=float(stats.binomtest(b,n,.5).pvalue) if n else 1.,method='exact McNemar')


def linear_regression(rows,target,confidence=.95):
    x=np.asarray(rows,dtype=float); y=_vector(target,3)
    if x.ndim!=2 or x.shape[0]!=len(y) or not 1<=x.shape[1]<=64 or len(y)<=x.shape[1]+1 or not np.isfinite(x).all() or not 0<confidence<1 or np.ptp(y)==0: raise ValueError('Invalid regression inputs')
    a=np.column_stack([np.ones(len(y)),x]); beta,_,rank,_=np.linalg.lstsq(a,y,rcond=None)
    if rank!=a.shape[1] or np.linalg.cond(a)>1e10: raise ValueError('Rank deficient or ill-conditioned design')
    residual=y-a@beta; df=len(y)-len(beta); rss=float(residual@residual)
    if rss<=np.finfo(float).eps*float(y@y): raise ValueError('Residual variance numerically zero')
    se=np.sqrt(np.diag(np.linalg.inv(a.T@a))*rss/df); q=stats.t.ppf((1+confidence)/2,df)
    return dict(coefficients=beta.tolist(),standard_errors=se.tolist(),p_values=(2*stats.t.sf(np.abs(beta/se),df)).tolist(),ci=np.column_stack([beta-q*se,beta+q*se]).tolist(),r_squared=float(1-rss/np.sum((y-y.mean())**2)),df=df,limitations=['Classical homoskedastic independent errors; descriptive fit, not validation'])
