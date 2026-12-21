"""Bounded independent/paired sample inference; no production data access."""
import math
from .scientific_inference import _sample


def compare_samples(a, b, *, method='welch', alpha=0.05):
    from scipy import stats
    a, b = _sample(a), _sample(b)
    if type(alpha) not in (int, float) or not 0 < alpha < 1:
        raise ValueError('Invalid alpha')
    if method == 'welch':
        result = stats.ttest_ind(a, b, equal_var=False)
        assumptions = ['Independent groups', 'Approximately normal sampling means']
    elif method == 'paired-t':
        if len(a) != len(b):
            raise ValueError('Paired samples must have equal lengths')
        result = stats.ttest_rel(a, b)
        assumptions = ['Matched pairs', 'Independent approximately normal differences']
    elif method == 'mann-whitney':
        result = stats.mannwhitneyu(a, b, alternative='two-sided', method='asymptotic')
        assumptions = ['Independent groups', 'Ordinal or continuous observations']
    elif method == 'wilcoxon':
        if len(a) != len(b):
            raise ValueError('Paired samples must have equal lengths')
        if a == b:
            raise ValueError('All paired differences zero')
        result = stats.wilcoxon(a, b, alternative='two-sided', method='approx')
        assumptions = ['Independent matched pairs', 'Symmetric difference distribution']
    else:
        raise ValueError('Unsupported method')
    statistic, p = float(result.statistic), float(result.pvalue)
    if not math.isfinite(statistic) or not math.isfinite(p):
        raise ValueError('Undefined test statistic')
    return dict(method=method, statistic=statistic, p_value=p, alpha=alpha,
                reject_null=p < alpha, n_a=len(a), n_b=len(b), assumptions=assumptions,
                limitations=['Unadjusted p-value; no causal interpretation', 'Assumptions not automatically verified'])
