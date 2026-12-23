"""Descriptive diagnostics for finite training observations."""
import numpy as np
from scipy import stats
from .research_common import vector

def distribution_profile(values):
    x = vector(values, minimum=4)
    q = np.quantile(x, [.25,.5,.75])
    spread = float(q[2]-q[0])
    return dict(n=int(x.size), mean=float(x.mean()), median=float(q[1]),
                sample_sd=float(x.std(ddof=1)), quartiles=q.tolist(),
                iqr=spread, tukey_outlier_count=int(np.sum((x<q[0]-1.5*spread)|(x>q[2]+1.5*spread))))

def shapiro_normality(values):
    x = vector(values, minimum=3, maximum=5000)
    if np.ptp(x)==0:
        raise ValueError('Constant sample: normality test undefined')
    r = stats.shapiro(x)
    return dict(n=int(x.size), statistic=float(r.statistic), p_value=float(r.pvalue),
                null='normal distribution')

CONTRACTS={'distribution_profile':('values',),'shapiro_normality':('values',)}
SPECS={}
