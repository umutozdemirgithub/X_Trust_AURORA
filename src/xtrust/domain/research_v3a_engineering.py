"""Metrological uncertainty for independent repeated measurements."""
import math
from scipy.stats import t
from .research_common import vector,confidence
def type_a_uncertainty(values,confidence_level=.95):
    x=vector(values)
    c=confidence(confidence_level)
    u=float(x.std(ddof=1)/math.sqrt(len(x)))
    k=float(t.ppf((1+c)/2,len(x)-1))
    m=float(x.mean())
    return dict(n=len(x),estimate=m,standard_uncertainty=u,coverage_factor=k,expanded_uncertainty=k*u,confidence_interval=[m-k*u,m+k*u],confidence_level=c)
CONTRACTS={'type_a_uncertainty':('values',)}
SAMPLED=set()
SPECS={}


def process_capability_normal(values,lower_spec,upper_spec):
    from .research_common import real,positive_spread
    x=vector(values,minimum=3)
    lo=real(lower_spec); hi=real(upper_spec)
    if lo>=hi: raise ValueError('Invalid specification limits')
    positive_spread(x)
    s=float(x.std(ddof=1)); m=float(x.mean())
    return dict(n=len(x),cp=(hi-lo)/(6*s),cpk=min(hi-m,m-lo)/(3*s),mean=m,sample_sd=s,assumptions=['stable process','approximately normal independent measurements'],qualification='descriptive estimate only')
CONTRACTS['process_capability_normal']=('values',)


def weibull_complete_lifetimes(values,mission_time):
    import numpy as np
    from scipy.stats import weibull_min
    from .research_common import real,positive_spread
    x=vector(values,minimum=3)
    t0=real(mission_time,minimum=0)
    if np.any(x<=0): raise ValueError('Positive lifetimes required')
    positive_spread(x)
    shape,_,scale=weibull_min.fit(x,floc=0)
    if not np.isfinite([shape,scale]).all() or min(shape,scale)<=0: raise ValueError('Invalid fit')
    return dict(shape=float(shape),scale=float(scale),reliability=float(weibull_min.sf(t0,shape,scale=scale)),n=len(x),assumption='independent complete uncensored lifetimes')
CONTRACTS['weibull_complete_lifetimes']=('values',)
