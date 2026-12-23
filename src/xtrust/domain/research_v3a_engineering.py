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
