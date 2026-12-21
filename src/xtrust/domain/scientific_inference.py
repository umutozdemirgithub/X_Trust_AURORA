"""Deterministic, bounded scientific inference with explicit limitations.

No third-party approximation is silently substituted for unavailable methods.
The routines below are pure, synthetic/unit-test capable, not a production API.
"""
import math
import random
import statistics
from .artifacts import canonical_json, digest


def _sample(values):
    if not isinstance(values, (list, tuple)) or not 2 <= len(values) <= 100_000:
        raise ValueError('At least two observations required; maximum 100000')
    if any(type(x) not in (int, float) or not math.isfinite(x) or abs(x)>1e100 for x in values):
        raise ValueError('Finite numeric observations only; no missing values')
    return tuple(float(x) for x in values)


def mean_interval(values, *, confidence=0.95):
    """Student-t two-sided mean CI (exact quantile via optional SciPy)."""
    x = _sample(values)
    if type(confidence) not in (float,int) or not 0 < confidence < 1: raise ValueError('Invalid confidence')
    try:
        from scipy.stats import t
    except ImportError as exc:
        raise RuntimeError('Student-t interval requires optional scipy; no normal substitution') from exc
    n=len(x); mean=statistics.mean(x); sd=statistics.stdev(x)
    half=t.ppf((1+confidence)/2,df=n-1)*sd/math.sqrt(n)
    return {'method':'Student t, two-sided', 'n':n, 'mean':mean, 'sample_sd':sd,
            'df':n-1,'confidence':confidence, 'ci':[mean-half,mean+half],
            'formula':'mean +/- t_(1-alpha/2,n-1) * s/sqrt(n)',
            'assumptions':['Independent observations','Approximately normal population for small n'],
            'limitations':['Selection bias, dependence and missingness not corrected']}


def bootstrap_mean(values, *, confidence=0.95, resamples=2000, seed=0, method='percentile'):
    """Percentile or BCa nonparametric CI; complete paired rows must be resampled jointly upstream."""
    x=_sample(values)
    if method not in ('percentile','bca') or type(resamples) is not int or not 200 <= resamples <= 100_000:
        raise ValueError('Unsupported method or resampling budget')
    if type(seed) is not int or not 0<=seed<2**64 or type(confidence) not in (int,float) or not 0 < confidence < 1:
        raise ValueError('Invalid seed/confidence')
    rng=random.Random(seed); n=len(x)
    mean=statistics.mean(x)
    samples=sorted(sum(x[rng.randrange(n)] for _ in range(n))/n for _ in range(resamples))
    def q(p):
        p=max(0.,min(1.,p)); pos=p*(resamples-1); lo=int(pos);hi=min(lo+1,resamples-1)
        return samples[lo]+(samples[hi]-samples[lo])*(pos-lo)
    alpha=(1-confidence)/2
    if method=='bca':
        from statistics import NormalDist
        norm=NormalDist()
        proportion=(sum(s<mean for s in samples)+0.5*sum(s==mean for s in samples))/resamples
        proportion=min(1-0.5/resamples,max(0.5/resamples,proportion))
        z0=norm.inv_cdf(proportion)
        jack=[(n*mean-v)/(n-1) for v in x]
        center=statistics.mean(jack); deltas=[center-v for v in jack]
        denom=6*sum(d*d for d in deltas)**1.5
        if denom==0: raise ValueError('BCa acceleration undefined (degenerate jackknife)')
        acceleration=sum(d**3 for d in deltas)/denom
        def adjust(p):
            z=norm.inv_cdf(p); term=z0+z; divisor=1-acceleration*term
            if divisor==0: raise ValueError('BCa correction singular')
            return norm.cdf(z0+term/divisor)
        alpha, upper=adjust(alpha),adjust(1-alpha)
    else:
        upper=1-alpha
    return {'method':method,'n':n,'seed':seed,'resamples':resamples,'confidence':confidence,
            'estimate':mean,'ci':[q(alpha),q(upper)],
            'statistic':'sample mean','formula':'bootstrap quantiles; BCa bias and jackknife acceleration' if method=='bca' else 'bootstrap empirical quantiles',
            'assumptions':['IID sampling units','Finite numeric complete observations'],
            'limitations':['Resampling does not fix leakage or nonrepresentative data','Monte Carlo uncertainty depends on resamples']}


def adjust_pvalues(p_values, method='holm'):
    """Holm familywise-error or Benjamini-Hochberg FDR adjustment, ties supported."""
    if method not in ('holm','benjamini-hochberg') or not isinstance(p_values,(list,tuple)) or not p_values:
        raise ValueError('Invalid p values/method')
    if any(type(p) not in (float,int) or not math.isfinite(p) or not 0<=p<=1 for p in p_values):
        raise ValueError('p-values must be within [0,1]')
    n=len(p_values);order=sorted(range(n),key=lambda i:p_values[i]);out=[0.]*n
    if method=='holm':
        cumulative=0.
        for j,i in enumerate(order):
            cumulative=max(cumulative,(n-j)*p_values[i]);out[i]=min(1.,cumulative)
    else:
        cumulative=1.
        for j in range(n-1,-1,-1):
            i=order[j];cumulative=min(cumulative,n*p_values[i]/(j+1));out[i]=min(1.,cumulative)
    return {'method':method,'n_tests':n,'adjusted':out,'assumptions':['A predeclared hypothesis family'],
            'limitations':['BH FDR control assumes independence or suitable positive dependence'] if method=='benjamini-hochberg' else []}


def hedges_g(x, y):
    """Independent-group standardized mean difference with small-sample correction."""
    a,b=_sample(x),_sample(y); na,nb=len(a),len(b);df=na+nb-2
    pooled=((na-1)*statistics.variance(a)+(nb-1)*statistics.variance(b))/df
    if pooled<=0 or df<=1:raise ValueError('Undefined pooled standard deviation/correction')
    d=(statistics.mean(a)-statistics.mean(b))/math.sqrt(pooled)
    correction=1-3/(4*df-1)
    return {'method':'Hedges g (approximate J correction)','n_a':na,'n_b':nb,'df':df,
            'estimate':d*correction, 'cohen_d':d,'formula':'(mean_a-mean_b)/pooled_sd * (1-3/(4*df-1))',
            'assumptions':['Independent groups','Pooled-variance effect scale'],
            'limitations':['Approximate J correction; unequal variances affect interpretation']}
