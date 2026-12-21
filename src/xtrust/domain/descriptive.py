"""Pure bounded descriptive primitives. No file access or runtime authorization."""
import math
import statistics


def describe(values):
    """Finite numeric observations only; None is missing, bool is not numeric."""
    if not isinstance(values, (list, tuple)) or len(values) > 100_000:
        raise ValueError('Expected bounded sequence')
    clean = []
    missing = 0
    for value in values:
        if value is None:
            missing += 1
        elif type(value) not in (int, float) or abs(value) > 1e100 or not math.isfinite(value):
            raise ValueError('Invalid numeric observation')
        else:
            clean.append(value)
    n = len(clean)
    result = dict(count=n, missing=missing, mean=None, median=None, sample_std=None,
                  minimum=None, maximum=None, q1=None, q3=None, iqr_outliers=None)
    if n:
        ordered = sorted(clean)
        def quantile(p):
            k = (n - 1) * p
            i = int(k)
            return ordered[i] + (ordered[min(i+1,n-1)]-ordered[i])*(k-i)
        q1, q3 = quantile(.25), quantile(.75)
        spread = q3-q1
        result.update(mean=statistics.mean(clean), median=statistics.median(clean),
                      minimum=ordered[0], maximum=ordered[-1], q1=q1, q3=q3,
                      sample_std=statistics.stdev(clean) if n>1 else None,
                      iqr_outliers=sum(x<q1-1.5*spread or x>q3+1.5*spread for x in clean))
    return result
