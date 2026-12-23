"""Bounded statistical kernels; no protected data access or model validation claims."""
import numpy as np
from scipy import stats


def _design(rows,target):
    x=np.asarray(rows,dtype=float); y=np.asarray(target,dtype=float)
    if x.ndim!=2 or y.ndim!=1 or len(x)!=len(y) or not 1<=x.shape[1]<=64 or not x.shape[1]+2<=len(y)<=100000 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Invalid design')
    x=np.column_stack([np.ones(len(y)),x])
    if np.linalg.matrix_rank(x)!=x.shape[1] or np.linalg.cond(x)>1e10: raise ValueError('Ill-conditioned design')
    return x,y


def generalized_linear_model(rows,target,family='binomial',confidence=.95):
    import statsmodels.api as sm
    x,y=_design(rows,target)
    if not 0<confidence<1: raise ValueError('Invalid confidence')
    if family=='binomial':
        if set(y)!={0.,1.}: raise ValueError('Both binary classes required')
        f=sm.families.Binomial()
    elif family=='poisson':
        if np.any(y<0) or np.any(y!=np.floor(y)) or np.ptp(y)==0: raise ValueError('Nonconstant counts required')
        f=sm.families.Poisson()
    else: raise ValueError('Unsupported family')
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('error',sm.tools.sm_exceptions.PerfectSeparationWarning)
        r=sm.GLM(y,x,family=f).fit(maxiter=100)
    if not r.converged or not np.isfinite(r.params).all() or not np.isfinite(r.bse).all(): raise ValueError('Fit failed')
    return dict(coefficients=r.params.tolist(),standard_errors=r.bse.tolist(),p_values=r.pvalues.tolist(),ci=r.conf_int(alpha=1-confidence).tolist(),aic=float(r.aic),limitations=['Model-based standard errors; no out-of-sample validation'])


def quantile_regression(rows,target,quantile=.5,confidence=.95):
    import statsmodels.api as sm
    x,y=_design(rows,target)
    if not 0<quantile<1 or not 0<confidence<1: raise ValueError('Invalid quantile or confidence')
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('error',sm.tools.sm_exceptions.IterationLimitWarning)
        r=sm.QuantReg(y,x).fit(q=quantile,max_iter=2000)
    ci=r.conf_int(alpha=1-confidence)
    if not np.isfinite(ci).all(): raise ValueError('Undefined inference')
    return dict(coefficients=r.params.tolist(),ci=ci.tolist(),quantile=quantile,limitations=['Asymptotic intervals; independent observations assumed'])


def instrumental_variables(rows,target,instruments,confidence=.95):
    from statsmodels.sandbox.regression.gmm import IV2SLS
    x,y=_design(rows,target); z=np.asarray(instruments,dtype=float)
    if z.ndim!=2 or len(z)!=len(y) or not x.shape[1]-1<=z.shape[1]<=64 or not np.isfinite(z).all() or not 0<confidence<1: raise ValueError('Invalid instruments')
    z=np.column_stack([np.ones(len(y)),z])
    if np.linalg.matrix_rank(z)!=z.shape[1] or np.linalg.matrix_rank(z.T@x)!=x.shape[1]: raise ValueError('Underidentified or singular instruments')
    r=IV2SLS(y,x,z).fit(); ci=r.conf_int(alpha=1-confidence)
    if not np.isfinite(ci).all(): raise ValueError('Undefined inference')
    return dict(coefficients=r.params.tolist(),ci=ci.tolist(),limitations=['All non-intercept regressors treated as endogenous; instrument validity and strength not established; classical covariance'])


def rank_omnibus(groups,method='kruskal'):
    a=[np.asarray(g,dtype=float) for g in groups]
    if not 3<=len(a)<=64 or any(g.ndim!=1 or len(g)<3 or not np.isfinite(g).all() for g in a): raise ValueError('Invalid groups')
    if method=='kruskal': r=stats.kruskal(*a)
    elif method=='friedman':
        if len({len(g) for g in a})!=1: raise ValueError('Matched groups required')
        r=stats.friedmanchisquare(*a)
    else: raise ValueError('Unsupported method')
    if not np.isfinite(r.statistic): raise ValueError('Undefined statistic')
    return dict(statistic=float(r.statistic),p_value=float(r.pvalue),method=method)


def beta_binomial_posterior(successes,trials,prior_alpha=1.,prior_beta=1.,confidence=.95):
    if type(successes)!=int or type(trials)!=int or not 0<=successes<=trials<=100000000 or not np.isfinite([prior_alpha,prior_beta,confidence]).all() or min(prior_alpha,prior_beta)<=0 or not 0<confidence<1: raise ValueError('Invalid counts or prior')
    a=prior_alpha+successes; b=prior_beta+trials-successes
    return dict(alpha=a,beta=b,mean=a/(a+b),credible_interval=stats.beta.ppf([(1-confidence)/2,(1+confidence)/2],a,b).tolist(),limitations=['Conjugate independent Bernoulli model; prior sensitivity not assessed'])


def fixed_effect_meta(effects,standard_errors,confidence=.95):
    e=np.asarray(effects,dtype=float); s=np.asarray(standard_errors,dtype=float)
    if e.ndim!=1 or e.shape!=s.shape or len(e)<2 or not np.isfinite(e).all() or not np.isfinite(s).all() or np.any(s<=0) or not 0<confidence<1: raise ValueError('Invalid study estimates')
    w=1/s**2; mean=float(w@e/w.sum()); se=float(1/np.sqrt(w.sum())); q=float(w@((e-mean)**2)); df=len(e)-1; z=stats.norm.ppf((1+confidence)/2)
    return dict(effect=mean,se=se,ci=[mean-z*se,mean+z*se],q=q,q_p_value=float(stats.chi2.sf(q,df)),i_squared=max(0.,(q-df)/q)*100 if q else 0.,limitations=['Common-effect inverse-variance model; independent estimates on common scale'])
