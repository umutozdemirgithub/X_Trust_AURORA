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


def paired_permutation_mean(first,second,resamples=9999,random_seed=0):
    import numpy as np
    from .research_common import integer,seed
    a,b=vector(first),vector(second)
    same_length(a,b)
    k=integer(resamples,minimum=99,maximum=100000)
    if len(a)*k>10000000: raise ValueError('Permutation resource limit')
    rng=np.random.default_rng(seed(random_seed))
    d=a-b; observed=float(d.mean())
    hits=sum(abs(float(np.mean(d*rng.choice([-1,1],size=len(d)))))>=abs(observed) for _ in range(k))
    return dict(estimate=observed,p_value=(hits+1)/(k+1),resamples=k,seed=random_seed,assumption='within-pair exchangeability under null')
CONTRACTS['paired_permutation_mean']=('first','second')


def categorical_cramers_v(first,second):
    import numpy as np
    from .research_common import labels
    a,la=labels(first); b,lb=labels(second)
    same_length(a,b)
    table=np.zeros((len(la),len(lb)),dtype=int)
    np.add.at(table,(a,b),1)
    r=stats.chi2_contingency(table,correction=False)
    return dict(n=len(a),statistic=float(r.statistic),p_value=float(r.pvalue),cramers_v=float(np.sqrt(r.statistic/(len(a)*min(len(la)-1,len(lb)-1)))),minimum_expected=float(r.expected_freq.min()),asymptotic_warning=bool(np.any(r.expected_freq<5)))
CONTRACTS['categorical_cramers_v']=('first','second')
CATEGORICAL={('categorical_cramers_v','first'),('categorical_cramers_v','second')}
