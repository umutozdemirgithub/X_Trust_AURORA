"""Engineering diagnostics on explicitly supplied observations, without implicit filtering."""
import numpy as np



def _vector(values, minimum=2):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or x.size < minimum or not np.isfinite(x).all():
        raise ValueError('Expected finite one-dimensional observations')
    return x


def individuals_moving_range(values):
    x = _vector(values, 3)
    mr = np.abs(np.diff(x)); center = float(x.mean()); r = float(mr.mean())
    sigma = r / 1.128
    lo, hi = center - 3*sigma, center + 3*sigma
    return {'center': center, 'sigma_within': sigma, 'lcl': lo, 'ucl': hi,
            'moving_ranges': mr.tolist(), 'mr_center': r, 'mr_lcl': 0., 'mr_ucl': 3.267*r,
            'outside_indices': np.flatnonzero((x < lo)|(x > hi)).tolist(),
            'limitations': ['Ordered individual observations; baseline must be stable', 'Limits estimated from supplied baseline; not specification limits']}


def process_capability(values, lower, upper):
    x = _vector(values, 3); lower, upper = float(lower), float(upper)
    if not np.isfinite([lower, upper]).all() or lower >= upper:
        raise ValueError('Invalid specification limits')
    s = float(x.std(ddof=1)); m = float(x.mean())
    if s <= 0: raise ValueError('Capability undefined for zero variance')
    return {'pp': (upper-lower)/(6*s), 'ppk': min(upper-m,m-lower)/(3*s),
            'mean': m, 'overall_sigma': s, 'n': len(x),
            'limitations': ['Overall sample deviation yields Pp/Ppk, not within-subgroup Cp/Cpk', 'Normality and process stability require independent assessment']}


def haar_decomposition(values, levels=1):
    x = _vector(values)
    if isinstance(levels, bool) or not isinstance(levels, (int, np.integer)) or not 1 <= levels <= 20 or len(x) % (2**levels):
        raise ValueError('Length must be divisible by 2**levels; no implicit padding')
    details = []; a = x.copy()
    for _ in range(levels):
        details.append(((a[::2]-a[1::2])/np.sqrt(2)).tolist())
        a = (a[::2]+a[1::2])/np.sqrt(2)
    return {'approximation': a.tolist(), 'details': details, 'levels': int(levels), 'wavelet': 'haar',
            'limitations': ['Orthogonal Haar DWT only; uniformly sampled observations; no padding']}


def combined_sum_uncertainty(estimates, standard_uncertainties, correlation=None):
    """Combined standard uncertainty for a sum of input estimates (unit sensitivities)."""
    x = _vector(estimates, 1); u = _vector(standard_uncertainties, 1)
    if x.shape != u.shape or np.any(u < 0): raise ValueError('Invalid uncertainty vector')
    scale=float(u.max())
    v=u/scale if scale else u
    if correlation is None:
        # Independent errors require O(n), not an n-by-n identity allocation.
        variance=float(v@v)
    else:
        if len(x)>1024:
            raise ValueError('Correlated uncertainty matrix exceeds resource budget')
        r=np.asarray(correlation,dtype=float)
        if r.shape != (len(x),len(x)) or not np.isfinite(r).all() or not np.allclose(r,r.T) or not np.allclose(np.diag(r),1) or np.any(np.abs(r)>1) or np.linalg.eigvalsh(r).min() < -1e-10:
            raise ValueError('Invalid correlation matrix')
        variance=float(v@r@v)
    uncertainty=scale*float(np.sqrt(max(0,variance)))
    return {'estimate': float(x.sum()), 'standard_uncertainty': uncertainty,
            'limitations': ['Linear sum only; input standard uncertainties must share output units; no coverage probability asserted']}
