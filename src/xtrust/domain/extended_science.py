"""Bounded synthetic qualification kernels; no production authorization."""
import numpy as np
from scipy import signal, stats
from .advanced_science import _matrix
from .scientific_inference import _sample


def _series(values):
    x = np.asarray(_sample(values))
    if len(x)>10000 or np.max(np.abs(x))>1e12 or np.ptp(x)==0:
        raise ValueError('Series must be nonconstant and within budget')
    return x


def autocorrelation(values, lags=20):
    x = _series(values)
    if type(lags) is not int or not 1<=lags<=min(256,len(x)-1):
        raise ValueError('Invalid lag count')
    c=x-x.mean(); denominator=c@c
    return [float(c[:len(c)-k]@c[k:]/denominator) for k in range(lags+1)]


def partial_autocorrelation(values, lags=10):
    x=_series(values)
    if type(lags) is not int or not 1<=lags<=min(64,(len(x)-1)//2):
        raise ValueError('Invalid lag count')
    ac=np.asarray(autocorrelation(values,lags)); out=[1.]
    for k in range(1,lags+1):
        m=ac[np.abs(np.arange(k)[:,None]-np.arange(k))]
        if np.linalg.cond(m)>1e10: raise ValueError('Ill-conditioned lag matrix')
        out.append(float(np.linalg.solve(m,ac[1:k+1])[-1]))
    return out


def _sampling(fs, segment, n):
    if type(fs) not in (int,float) or not np.isfinite(fs) or not 1e-6<=fs<=1e9:
        raise ValueError('Invalid sampling frequency')
    if type(segment) is not int or not 4<=segment<=min(n,1024):
        raise ValueError('Invalid segment')


def stft(values, fs, segment=128):
    x=_series(values); _sampling(fs,segment,len(x))
    f,t,z=signal.stft(x,fs=fs,nperseg=segment,noverlap=segment//2,boundary=None,padded=False)
    return dict(frequency=f.tolist(),time=t.tolist(),magnitude=np.abs(z).tolist(),unit='STFT magnitude',window='Hann',assumption='Uniform sampling')


def coherence(a,b,fs,segment=128):
    x,y=_series(a),_series(b)
    if len(x)!=len(y): raise ValueError('Matched series required')
    _sampling(fs,segment,len(x))
    if len(x)<2*segment: raise ValueError('Multiple segments required')
    f,c=signal.coherence(x,y,fs=fs,nperseg=segment)
    if not np.isfinite(c).all(): raise ValueError('Undefined coherence')
    return dict(frequency=f.tolist(),values=np.clip(c,0,1).tolist(),assumption='Uniform synchronized sampling')


def vif(rows):
    x=_matrix(rows)
    if x.shape[1]<2 or len(x)<=x.shape[1]: raise ValueError('Insufficient dimensions')
    c=x-x.mean(axis=0); sd=np.linalg.norm(c,axis=0)
    if np.any(sd==0): raise ValueError('Constant feature')
    z=c/sd; r=z.T@z
    if np.linalg.cond(r)>1e10: raise ValueError('Collinear features')
    return np.diag(np.linalg.inv(r)).tolist()


def partial_correlation(rows):
    x=_matrix(rows)
    if x.shape[1]<2 or len(x)<=x.shape[1]: raise ValueError('Insufficient dimensions')
    c=x-x.mean(axis=0); sd=np.linalg.norm(c,axis=0)
    if np.any(sd==0): raise ValueError('Constant feature')
    z=c/sd; r=z.T@z
    if np.linalg.cond(r)>1e10: raise ValueError('Collinear features')
    p=np.linalg.inv(r); out=-p/np.sqrt(np.outer(np.diag(p),np.diag(p))); np.fill_diagonal(out,1)
    return out.tolist()


def tukey(groups):
    if not isinstance(groups,(list,tuple)) or not 2<=len(groups)<=16: raise ValueError('Invalid groups')
    g=[_series(v) for v in groups]
    if sum(map(len,g))>20000: raise ValueError('Observation budget exceeded')
    r=stats.tukey_hsd(*g); ci=r.confidence_interval()
    if not all(np.isfinite(a).all() for a in (r.statistic,r.pvalue,ci.low,ci.high)): raise ValueError('Undefined comparison')
    return dict(comparisons=[dict(i=i,j=j,difference=float(r.statistic[i,j]),p_adjusted=float(r.pvalue[i,j]),ci=[float(ci.low[i,j]),float(ci.high[i,j])]) for i in range(len(g)) for j in range(i+1,len(g))],assumptions='Independent normal groups, equal variances',confidence=.95)
