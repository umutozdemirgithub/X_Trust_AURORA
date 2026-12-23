"""Paired measurement agreement and internal consistency, on supplied training data only."""
import numpy as np
from scipy.stats import t


def _matrix(values, min_rows=3):
    a = np.asarray(values, dtype=float)
    if a.ndim != 2 or a.shape[0] < min_rows or not np.isfinite(a).all():
        raise ValueError('Expected finite complete observations in a two-dimensional matrix')
    return a


def bland_altman(values, confidence=0.95):
    """Independent pairs; normal differences; approximate t-based limits CIs."""
    a = _matrix(values)
    if a.shape[1] != 2 or not 0 < confidence < 1:
        raise ValueError('Expected two paired measurements and valid confidence')
    n = len(a)
    d = a[:, 0] - a[:, 1]
    bias, sd = float(d.mean()), float(d.std(ddof=1))
    z = 1.959963984540054
    q = float(t.ppf((1+confidence)/2, n-1))
    half = q*sd/np.sqrt(n)
    loa_half = q*sd*np.sqrt(1/n+z*z/(2*(n-1)))
    lower, upper = bias-z*sd, bias+z*sd
    return {'n':n,'bias':bias,'sd_difference':sd,'limits_of_agreement':[lower,upper],
            'bias_ci':[bias-half,bias+half], 'lower_limit_ci':[lower-loa_half,lower+loa_half],
            'upper_limit_ci':[upper-loa_half,upper+loa_half], 'confidence':confidence,
            'agreement_coverage':0.95,'pair_means':a.mean(axis=1).tolist(),'differences':d.tolist(),
            'limitations':['Independent pairs assumed','Normal and homoscedastic differences assumed','Clinical or engineering acceptance limits must be specified independently']}


def cronbach_alpha(values):
    """Raw-score alpha; items must already be consistently keyed."""
    a = _matrix(values)
    k = a.shape[1]
    if k < 2:
        raise ValueError('At least two items required')
    total = float(a.sum(axis=1).var(ddof=1))
    if total <= 0:
        raise ValueError('Total score variance must be positive')
    alpha = k/(k-1)*(1-float(a.var(axis=0,ddof=1).sum())/total)
    return {'n':len(a),'items':k,'alpha':alpha,'limitations':['Not evidence of unidimensionality','No automatic reverse scoring','Complete cases only; missing values rejected']}
