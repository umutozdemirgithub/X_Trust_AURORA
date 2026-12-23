"""Uniformly sampled serial dependence, using zero-padded FFT correlation."""
import numpy as np
from scipy.signal import correlate
from .research_common import vector,integer,positive_spread

def sample_autocorrelation(values,max_lag=10):
    x=vector(values,minimum=4)
    k=integer(max_lag,minimum=1,maximum=len(x)-1)
    positive_spread(x)
    # Center after scaling to avoid overflow in sums of squares.
    z=x/np.max(np.abs(x))
    z=z-z.mean()
    positive_spread(z)
    ac=correlate(z,z,mode='full',method='fft')[len(z)-1:len(z)+k]
    result=ac/ac[0]
    result[0]=1.
    return dict(n=len(x),lags=list(range(k+1)),autocorrelation=result.tolist(),
                assumption='equally spaced observations; weak stationarity for inference',
                normalization='common lag-zero sum of squares')
CONTRACTS={'sample_autocorrelation':('values',)}
SAMPLED={'sample_autocorrelation'}
SPECS={}
