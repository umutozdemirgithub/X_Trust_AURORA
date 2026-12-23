"""Exploratory mixed-effects, mediation, forecasting and calibration kernels."""
import numpy as np
from scipy.stats import norm
from .research_common import (vector,matrix,labels,same_length,confidence,integer,
                              seed,condition_ok,positive_spread,require_module)
from .research_errors import NumericalError


def random_intercept_mixed_lm(rows,target,groups,confidence_level=.95,reml=True):
    """Gaussian random-intercept model; independent groups, normal random effects."""
    import warnings
    sm=require_module('statsmodels.api','Gaussian mixed-effects inference')
    x=matrix(rows,min_rows=20,max_cols=16,max_rows=10000)
    y=vector(target,minimum=20,maximum=10000)
    g,names=labels(groups,minimum_groups=4)
    same_length(x,y,g)
    if type(reml) is not bool or np.any(np.bincount(g)<2) or len(y)<=x.shape[1]+len(names):
        raise ValueError('Repeated observations in at least four groups and valid REML flag required')
    c=confidence(confidence_level)
    a=np.column_stack([np.ones(len(y)),x])
    condition_ok(a);positive_spread(y)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        fit=sm.MixedLM(y,a,groups=g).fit(reml=reml,method='lbfgs',maxiter=200,disp=False)
    if not fit.converged or any('singular' in str(w.message).lower() or 'boundary' in str(w.message).lower() or 'not positive definite' in str(w.message).lower() for w in caught):
        raise NumericalError('Mixed model convergence, boundary or Hessian failure')
    beta=np.asarray(fit.fe_params);se=np.asarray(fit.bse_fe)
    between=float(np.asarray(fit.cov_re)[0,0]);within=float(fit.scale)
    if not np.isfinite([*beta,*se,between,within]).all() or min(between,within,*se)<=0:
        raise NumericalError('Mixed model uncertainty undefined')
    q=norm.isf((1-c)/2)
    return dict(n=len(y),groups=len(names),estimator='REML' if reml else 'ML',
                fixed_effects=beta.tolist(),standard_errors=se.tolist(),
                confidence_intervals=np.column_stack([beta-q*se,beta+q*se]).tolist(),
                p_values=(2*norm.sf(np.abs(beta/se))).tolist(),
                random_intercept_variance=between,residual_variance=within,
                icc=between/(between+within),confidence_level=c,
                warnings=[str(w.message) for w in caught],
                limitations=['Gaussian random-intercept model only','Asymptotic Wald inference; few clusters can be unreliable','Independent groups and normal residuals/random effects assumed'])


def mediation_indirect_bootstrap(predictor,mediator,target,resamples=999,random_seed=0,confidence_level=.95):
    """Linear mediation path product with paired-row percentile bootstrap."""
    x,m,y=[vector(v,minimum=20,maximum=10000) for v in (predictor,mediator,target)]
    same_length(x,m,y)
    b=integer(resamples,minimum=199,maximum=10000)
    if b*len(x)>2_000_000: raise ValueError('Bootstrap resource budget')
    c=confidence(confidence_level);rng=np.random.default_rng(seed(random_seed))
    def paths(a,z,t):
        a1=np.column_stack([np.ones(len(a)),a])
        a2=np.column_stack([a1,z])
        condition_ok(a1);condition_ok(a2)
        av=np.linalg.lstsq(a1,z,rcond=None)[0][1]
        bv=np.linalg.lstsq(a2,t,rcond=None)[0]
        total=np.linalg.lstsq(a1,t,rcond=None)[0][1]
        return float(av),float(bv[2]),float(bv[1]),float(total)
    a,beta,direct,total=paths(x,m,y)
    # Do not silently drop rank-deficient bootstrap replicates.
    boot=[]
    for _ in range(b):
        ix=rng.integers(0,len(x),len(x))
        a0,b0,_,_=paths(x[ix],m[ix],y[ix]);boot.append(a0*b0)
    return dict(n=len(x),path_a=a,path_b=beta,direct_effect=direct,total_effect=total,
                indirect_effect=a*beta,confidence_interval=np.quantile(boot,[(1-c)/2,1-(1-c)/2]).tolist(),
                confidence_level=c,resamples=b,seed=random_seed,causal_identification=False,
                limitations=['Independent rows and linear additive paths; percentile bootstrap','No proof of temporal ordering, no unmeasured confounding or causal mediation'])


def autoregressive_forecast(values,lags=1,horizon=5,confidence_level=.95):
    """Conditional stationary AR(p) forecast with innovation-only prediction intervals."""
    x=vector(values,minimum=30,maximum=100000)
    p=integer(lags,minimum=1,maximum=30);h=integer(horizon,minimum=1,maximum=1000)
    if len(x)<max(30,5*(p+1)): raise ValueError('Insufficient observations for requested AR order')
    c=confidence(confidence_level);positive_spread(x)
    a=np.column_stack([np.ones(len(x)-p)]+[x[p-i:len(x)-i] for i in range(1,p+1)])
    condition_ok(a)
    y=x[p:];beta=np.linalg.lstsq(a,y,rcond=None)[0];phi=beta[1:]
    if np.max(np.abs(np.roots(np.r_[1.,-phi])))>=1-1e-8:
        raise NumericalError('Nonstationary or near-unit-root AR fit')
    r=y-a@beta;df=len(y)-len(beta);sigma2=float(r@r/df)
    if not np.isfinite(sigma2) or sigma2<=0: raise NumericalError('Undefined innovation variance')
    history=list(x[-p:]);forecast=[];weights=[1.];variance=[]
    for step in range(h):
        value=float(beta[0]+phi@np.asarray(history[-p:][::-1]));forecast.append(value);history.append(value)
        if step:
            weights.append(sum(float(phi[j-1])*weights[step-j] for j in range(1,min(step,p)+1)))
        variance.append(sigma2*sum(w*w for w in weights))
    band=norm.isf((1-c)/2)*np.sqrt(variance)
    return dict(n=len(x),lags=p,horizon=h,coefficients=beta.tolist(),innovation_variance=sigma2,
                forecast=forecast,prediction_intervals=np.column_stack([np.asarray(forecast)-band,np.asarray(forecast)+band]).tolist(),
                confidence_level=c,validation_status='TRAIN_FIT_ONLY',
                limitations=['Regular stationary AR process with independent normal innovations','Intervals condition on estimated coefficients; parameter uncertainty omitted','No validation or test performance claim'])


def binary_calibration_logistic(probabilities,target,confidence_level=.95):
    """Joint calibration intercept and slope on supplied interior probabilities."""
    import warnings
    sm=require_module('statsmodels.api','Binary calibration model')
    p,y=vector(probabilities,minimum=20,maximum=100000),vector(target,minimum=20,maximum=100000)
    same_length(p,y);c=confidence(confidence_level)
    if np.any((p<=0)|(p>=1)) or set(y)!={0.,1.}:
        raise ValueError('Interior probabilities and both binary outcomes required')
    z=np.log(p)-np.log1p(-p)
    a=np.column_stack([np.ones(len(p)),z]);condition_ok(a)
    with warnings.catch_warnings():
        warnings.simplefilter('error',sm.tools.sm_exceptions.PerfectSeparationWarning)
        fit=sm.GLM(y,a,family=sm.families.Binomial()).fit(maxiter=100)
    if not fit.converged or not np.isfinite([*fit.params,*fit.bse]).all() or np.any(fit.bse<=0):
        raise NumericalError('Calibration fit failed')
    ci=fit.conf_int(alpha=1-c)
    return dict(n=len(y),intercept=float(fit.params[0]),slope=float(fit.params[1]),
                intercept_ci=ci[0].tolist(),slope_ci=ci[1].tolist(),confidence_level=c,
                brier_score=float(np.mean((p-y)**2)),
                limitations=['Joint logistic recalibration; ideal intercept 0, slope 1','Supplied probability provenance not established; not out-of-sample validation'])

CONTRACTS={
 'random_intercept_mixed_lm':('rows','target','groups'),
 'mediation_indirect_bootstrap':('predictor','mediator','target'),
 'autoregressive_forecast':('values',),
 'binary_calibration_logistic':('probabilities','target'),
}
MATRIX={('random_intercept_mixed_lm','rows')}
CATEGORICAL={('random_intercept_mixed_lm','groups')}
SAMPLED={'autoregressive_forecast'}
