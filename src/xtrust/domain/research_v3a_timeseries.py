"""Chronological serial dependence diagnostics."""
import numpy as np
from .research_common import vector,integer,positive_spread
def sample_autocorrelation(values,max_lag=10):
    x=vector(values,minimum=4)
    k=integer(max_lag,minimum=1,maximum=len(x)-1)
    positive_spread(x)
    z=x-x.mean()
    return dict(n=len(x),lags=list(range(k+1)),autocorrelation=[float(np.dot(z[:len(z)-i],z[i:])/np.dot(z,z)) for i in range(k+1)])
CONTRACTS={'sample_autocorrelation':('values',)}
ORDERED={'sample_autocorrelation'}
SPECS={}
