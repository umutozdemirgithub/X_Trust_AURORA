"""Additional bounded research kernels; no protected data access."""
import numpy as np
from scipy import stats
from .research_quality import _vector


def fixed_effects_panel(rows, target, groups):
    """Within estimator with classical standard errors; not causal identification."""
    x=np.asarray(rows,float); y=_vector(target,3); g=np.asarray(groups)
    if x.ndim!=2 or x.shape[0]!=len(y) or not 1<=x.shape[1]<=64 or g.shape!=y.shape or not np.isfinite(x).all():
        raise ValueError('Invalid panel inputs')
    labels,idx=np.unique(g,return_inverse=True)
    if len(labels)<2 or np.any(np.bincount(idx)<2): raise ValueError('At least two groups with repeated observations required')
    a=x.copy(); b=y.copy()
    for i in range(len(labels)):
        mask=idx==i; a[mask]-=x[mask].mean(0); b[mask]-=y[mask].mean()
    df=len(y)-len(labels)-x.shape[1]
    if df<=0 or np.linalg.matrix_rank(a)!=x.shape[1] or np.linalg.cond(a)>1e8: raise ValueError('Unidentified within model')
    beta=np.linalg.lstsq(a,b,rcond=None)[0]; e=b-a@beta; rss=float(e@e)
    if rss<=np.finfo(float).eps*float(b@b): raise ValueError('Zero residual variance')
    se=np.sqrt(np.diag(np.linalg.inv(a.T@a))*rss/df)
    return dict(coefficients=beta.tolist(),standard_errors=se.tolist(),p_values=(2*stats.t.sf(abs(beta/se),df)).tolist(),df=df,groups=len(labels),limitations=['Classical independent homoskedastic errors; not cluster robust; no causal identification'])


def difference_in_differences(control_pre,control_post,treated_pre,treated_post):
    """Paired panel two-period contrast with Welch inference on changes."""
    a,b,c,d=[_vector(v,3) for v in (control_pre,control_post,treated_pre,treated_post)]
    if a.shape!=b.shape or c.shape!=d.shape: raise ValueError('Paired observations required within each group')
    x=d-c; y=b-a; v=x.var(ddof=1)/len(x); w=y.var(ddof=1)/len(y)
    if v+w<=0: raise ValueError('Zero change variance')
    df=(v+w)**2/(v*v/(len(x)-1)+w*w/(len(y)-1)); se=np.sqrt(v+w); est=x.mean()-y.mean(); q=stats.t.ppf(.975,df)
    return dict(estimate=float(est),standard_error=float(se),df=float(df),p_value=float(2*stats.t.sf(abs(est/se),df)),ci=[float(est-q*se),float(est+q*se)],limitations=['Parallel trends, no spillover and independent units required; assumptions not established by two periods'])


def nominal_krippendorff(ratings):
    """Rows are units, columns raters; None denotes missing rating."""
    from collections import Counter
    if not isinstance(ratings,list) or not ratings or len(ratings)>100000: raise ValueError('Invalid ratings')
    total=0; disagreement=0.; counts=Counter()
    for row in ratings:
        if not isinstance(row,list) or len(row)>1000: raise ValueError('Invalid rating row')
        vals=[v for v in row if v is not None]
        if any(not isinstance(v,str) for v in vals): raise ValueError('Nominal labels must be strings')
        n=len(vals)
        if n<2: continue
        c=Counter(vals); counts.update(c); total+=n
        disagreement+=(n*n-sum(k*k for k in c.values()))/(n-1)
    if total<2: raise ValueError('No comparable ratings')
    expected=(total*total-sum(k*k for k in counts.values()))/(total*(total-1))
    if expected==0: raise ValueError('Undefined agreement for constant labels')
    return dict(alpha=float(1-(disagreement/total)/expected),observed_disagreement=disagreement/total,expected_disagreement=expected,comparable_ratings=total)
