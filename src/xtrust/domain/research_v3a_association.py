"""Rank association with explicit tie-aware inference."""
from scipy import stats
from .research_common import vector, same_length, positive_spread

def kendall_tau_b(first, second):
    a,b=vector(first,minimum=3),vector(second,minimum=3)
    same_length(a,b)
    positive_spread(a)
    positive_spread(b)
    r=stats.kendalltau(a,b,variant='b',method='auto')
    return dict(n=len(a), estimate=float(r.statistic), p_value=float(r.pvalue),
                method='Kendall tau-b', alternative='two-sided')

CONTRACTS={'kendall_tau_b':('first','second')}
SPECS={}
