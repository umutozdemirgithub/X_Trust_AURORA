"""Kaplan–Meier estimator for independent, right-censored observations.
No implicit data access, fitting of holdouts, or treatment recommendations.
"""
import numpy as np
from scipy.stats import norm


def kaplan_meier(durations, events, confidence=0.95):
    """Product-limit estimates with Greenwood log-log pointwise intervals."""
    t = np.asarray(durations, dtype=float)
    e = np.asarray(events)
    if (t.ndim != 1 or e.shape != t.shape or len(t) < 2
            or not np.isfinite(t).all() or (t < 0).any()
            or not np.isin(e, [0, 1]).all() or not 0 < confidence < 1):
        raise ValueError('Invalid right-censored observations or confidence')
    order = np.argsort(t, kind='stable')
    t, e = t[order], e[order].astype(int)
    times, starts, counts = np.unique(t, return_index=True, return_counts=True)
    deaths = np.add.reduceat(e, starts)
    s, g, median = 1.0, 0.0, None
    rows = []
    z = float(norm.ppf((1 + confidence) / 2))
    for time, start, count, d in zip(times, starts, counts, deaths):
        n = len(t) - int(start)
        d = int(d)
        s *= 1 - d / n
        if 0 < s < 1:
            g += d / (n * (n - d))
            eta = np.log(-np.log(s))
            se = np.sqrt(g) / abs(np.log(s))
            lower, upper = np.exp(-np.exp(eta + z * se)), np.exp(-np.exp(eta - z * se))
        else:
            lower = upper = None  # boundary interval not estimated by log-log method
        if median is None and s <= 0.5:
            median = float(time)
        rows.append(dict(time=float(time), at_risk=n, events=d, censored=int(count)-d,
                         survival=float(s), ci_lower=None if lower is None else float(lower),
                         ci_upper=None if upper is None else float(upper)))
    return dict(n=len(t), events=int(e.sum()), median=median, confidence=confidence, rows=rows,
                limitations=['Independent observations and noninformative right censoring assumed',
                             'No delayed entry or competing risks', 'Pointwise intervals; boundary intervals unavailable'])
