"""Pure prospective research design calculations; no dataset or holdout access."""
import math
from scipy.stats import nct, t


def independent_t_power(n_per_group, effect, alpha=0.05):
    """Two-sided equal-size independent Student t test, standardized effect."""
    if type(n_per_group) is not int or not 2 <= n_per_group <= 1000000:
        raise ValueError('Invalid group size')
    if type(effect) not in (int, float) or not math.isfinite(effect) or not 0 <= effect <= 10:
        raise ValueError('Invalid standardized effect')
    if type(alpha) not in (int, float) or not 0 < alpha < 1:
        raise ValueError('Invalid alpha')
    df = 2*n_per_group-2
    critical = t.ppf(1-alpha/2, df)
    delta = effect*math.sqrt(n_per_group/2)
    return float(nct.cdf(-critical, df, delta)+nct.sf(critical, df, delta))


def independent_t_sample_size(effect, target_power=0.8, alpha=0.05):
    """Minimum integer group size under the stated prospective design."""
    if not 0 < effect <= 10 or not alpha < target_power < 1:
        raise ValueError('Invalid prospective design')
    lo, hi = 2, 2
    while independent_t_power(hi, effect, alpha) < target_power:
        if hi >= 1000000:
            raise ValueError('Required sample exceeds supported budget')
        hi = min(hi*2, 1000000)
    while lo < hi:
        mid = (lo+hi)//2
        if independent_t_power(mid, effect, alpha) >= target_power:
            hi = mid
        else:
            lo = mid+1
    return dict(n_per_group=lo, total_n=2*lo, power=independent_t_power(lo,effect,alpha), effect=effect, alpha=alpha, target_power=target_power, assumptions=['Independent groups','Equal allocation','Common variance','Prospective standardized effect'], limitations=['Not observed post-hoc power','No attrition or clustering adjustment'])
