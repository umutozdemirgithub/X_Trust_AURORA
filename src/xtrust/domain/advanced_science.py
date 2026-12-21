"""Bounded numerical kernels for synthetic qualification; not a production entrypoint."""
import numpy as np
from scipy import stats, signal
from .scientific_inference import _sample


def _matrix(rows):
    if not isinstance(rows, (list, tuple)) or not 3 <= len(rows) <= 10000:
        raise ValueError('Invalid row count')
    if not isinstance(rows[0], (list, tuple)) or not 1 <= len(rows[0]) <= 64:
        raise ValueError('Invalid feature count')
    if any(not isinstance(r, (list, tuple)) or len(r) != len(rows[0]) or any(type(v) not in (int,float) for v in r) for r in rows):
        raise ValueError('Rectangular numeric matrix required')
    x = np.asarray(rows, dtype=float)
    if not np.isfinite(x).all() or np.max(np.abs(x)) > 1e12:
        raise ValueError('Nonfinite or excessive magnitude')
    return x


def omnibus(groups, method='anova'):
    if not isinstance(groups, (list, tuple)) or not 3 <= len(groups) <= 32:
        raise ValueError('3–32 groups required')
    g = [_sample(v) for v in groups]
    if method == 'anova':
        r = stats.f_oneway(*g)
        assumptions = 'Independent normal groups, equal variances'
    elif method == 'welch-anova':
        r = stats.f_oneway(*g, equal_var=False)
        assumptions = 'Independent approximately normal groups'
    elif method == 'kruskal':
        r = stats.kruskal(*g)
        assumptions = 'Independent ordinal or continuous groups'
    elif method == 'friedman':
        if len({len(v) for v in g}) != 1: raise ValueError('Matched groups required')
        r = stats.friedmanchisquare(*g)
        assumptions = 'Independent blocks, matched observations'
    else: raise ValueError('Unknown method')
    if not np.isfinite([r.statistic,r.pvalue]).all(): raise ValueError('Undefined statistic')
    return dict(method=method, statistic=float(r.statistic), p_value=float(r.pvalue), assumptions=assumptions, limitations='Omnibus only; assumptions not verified; no causal inference')


def robust_scores(rows):
    x = _matrix(rows)
    med = np.median(x,axis=0)
    mad = np.median(np.abs(x-med),axis=0)
    if np.any(mad == 0): raise ValueError('Zero MAD; robust score undefined')
    return (0.6744897501960817*(x-med)/mad).tolist()


def mahalanobis(rows):
    x = _matrix(rows)
    if x.shape[0] <= x.shape[1]: raise ValueError('Insufficient rows')
    c = x-x.mean(axis=0)
    cov = c.T@c/(len(x)-1)
    if np.linalg.matrix_rank(cov) != x.shape[1] or np.linalg.cond(cov)>1e10: raise ValueError('Singular or ill-conditioned covariance')
    return np.sqrt(np.maximum(0,np.einsum('ij,ji->i',c,np.linalg.solve(cov,c.T)))).tolist()


def correlation(rows, method='pearson'):
    x = _matrix(rows)
    if np.any(np.ptp(x,axis=0)==0): raise ValueError('Constant feature')
    funcs = {'pearson':stats.pearsonr,'spearman':stats.spearmanr,'kendall':stats.kendalltau}
    if method not in funcs: raise ValueError('Unknown method')
    if x.shape[1]>32: raise ValueError('Correlation feature budget exceeded')
    out = np.eye(x.shape[1])
    for i in range(x.shape[1]):
        for j in range(i): out[i,j]=out[j,i]=funcs[method](x[:,i],x[:,j]).statistic
    return out.tolist()


def pca(rows, components=2):
    x = _matrix(rows)
    if type(components) is not int or not 1 <= components <= min(x.shape[0]-1,x.shape[1]): raise ValueError('Invalid component count')
    c = x-x.mean(axis=0)
    u,s,v = np.linalg.svd(c,full_matrices=False)
    if not np.any(s): raise ValueError('Zero total variance')
    return dict(scores=(u[:,:components]*s[:components]).tolist(), loadings=v[:components].tolist(), explained_ratio=(s[:components]**2/np.sum(s**2)).tolist(), scaling='centered, not standardized')


def spectrum(values, fs, method='welch', segment=256):
    x = np.asarray(_sample(values))
    if type(fs) not in (int,float) or not np.isfinite(fs) or not 0<fs<=1e9: raise ValueError('Invalid sampling frequency')
    if method == 'fft':
        f=np.fft.rfftfreq(len(x),1/fs); y=np.abs(np.fft.rfft(x))/len(x)
        y[1:-1 if len(x)%2==0 else None]*=2
        unit='one-sided amplitude'
    elif method == 'welch':
        if type(segment) is not int or not 2<=segment<=len(x): raise ValueError('Invalid segment')
        f,y=signal.welch(x,fs=fs,nperseg=segment); unit='power per Hz'
    else: raise ValueError('Unknown spectrum method')
    return dict(frequency=f.tolist(), values=y.tolist(), unit=unit, assumption='Uniform sampling; frequency in Hz')
