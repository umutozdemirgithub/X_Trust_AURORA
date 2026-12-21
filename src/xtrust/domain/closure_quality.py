"""Bounded descriptive profiling; no authorization or external IO."""
import numpy as np
from scipy import stats
from .artifacts import canonical_json

def profile(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000 or not isinstance(rows[0], dict) or not 1 <= len(rows[0]) <= 128:
        raise ValueError('Invalid profiling dimensions')
    keys = set(rows[0])
    if any(not isinstance(r, dict) or set(r) != keys for r in rows):
        raise ValueError('Inconsistent schema')
    columns = {}
    for k in sorted(keys):
        vals = [r[k] for r in rows if r[k] is not None]
        unique = len({canonical_json(v) for v in vals})
        columns[k] = dict(nonnull=len(vals), missing=len(rows)-len(vals), cardinality=unique, constant=bool(vals) and unique==1, types=sorted({type(v).__name__ for v in vals}))
    return dict(rows=len(rows), columns=columns, duplicate_rows=len(rows)-len({canonical_json(r) for r in rows}))

def robust_summary(values):
    x=np.asarray(values,dtype=float)
    if x.ndim!=1 or not 3<=x.size<=10000 or not np.isfinite(x).all(): raise ValueError('Invalid sample')
    q=np.quantile(x,[.25,.5,.75]); mad=np.median(np.abs(x-q[1]))
    return dict(median=float(q[1]), iqr=float(q[2]-q[0]), mad=float(mad), trimmed_mean=float(stats.trim_mean(x,.1)))

def normality(values):
    x=np.asarray(values,dtype=float)
    if x.ndim!=1 or not 3<=x.size<=5000 or not np.isfinite(x).all() or np.ptp(x)==0: raise ValueError('Invalid sample')
    r=stats.shapiro(x)
    return dict(W=float(r.statistic), p=float(r.pvalue), test='Shapiro-Wilk')

METHODS=('Dataset profile','Cardinality','Constant scan','Exact duplicates','Robust summary','Shapiro-Wilk')
def preview(method):
    if method in METHODS[:4]: result=profile([{'x':1,'y':'a'},{'x':1,'y':'a'},{'x':None,'y':'a'}])
    elif method=='Robust summary': result=robust_summary([1,2,3,4,100])
    elif method=='Shapiro-Wilk': result=normality([1,2,3,4,5])
    else: raise ValueError('Unknown method')
    return dict(method=method,result=str(result),note='Fixed synthetic fixture; no production authorization')
