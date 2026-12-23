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


def logrank_two_sample(durations, events, groups):
    """Unweighted two-sample log-rank test, with hypergeometric tie variance."""
    from scipy.stats import chi2
    t = np.asarray(durations, dtype=float)
    e = np.asarray(events)
    g = np.asarray(groups)
    if (t.ndim != 1 or e.shape != t.shape or g.shape != t.shape
            or not np.isfinite(t).all() or (t < 0).any()
            or not np.isin(e, [0, 1]).all() or not np.isin(g, [0, 1]).all()
            or len(np.unique(g)) != 2):
        raise ValueError('Expected valid durations, binary events and two groups coded 0/1')
    observed = expected = variance = 0.0
    for time in np.unique(t[e == 1]):
        risk = t >= time
        n = int(risk.sum())
        n1 = int((risk & (g == 1)).sum())
        deaths = (t == time) & (e == 1)
        d = int(deaths.sum())
        observed += int((deaths & (g == 1)).sum())
        expected += d * n1 / n
        if n > 1:
            variance += d * (n-d) * n1 * (n-n1) / (n*n*(n-1))
    if variance <= 0:
        raise ValueError('Log-rank variance is zero; comparison is not estimable')
    statistic = (observed-expected)**2 / variance
    return dict(statistic=statistic, df=1, p_value=float(chi2.sf(statistic, 1)),
                observed_group1=observed, expected_group1=expected, variance=variance,
                limitations=['Independent observations; noninformative censoring',
                             'Asymptotic chi-square approximation; proportional hazards favors power',
                             'No adjustment for covariates or competing risks'])
