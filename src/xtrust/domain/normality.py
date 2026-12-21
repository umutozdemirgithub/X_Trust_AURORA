"""Bounded numerical plot primitives; no inference of normality from plots."""
import math
from statistics import NormalDist
from .descriptive import describe


def qq_normal(values):
    describe(values)
    ordered = sorted(v for v in values if v is not None)
    n = len(ordered)
    return [(NormalDist().inv_cdf((i + .5)/n), v) for i,v in enumerate(ordered)]


def gaussian_kde(values, points=128):
    summary = describe(values)
    if type(points) is not int or not 2 <= points <= 256:
        raise ValueError('Invalid grid size')
    clean = [v for v in values if v is not None]
    if len(clean)*points > 2_000_000:
        raise ValueError('KDE computation budget exceeded')
    sd = summary['sample_std']
    if not sd:
        return dict(bandwidth=None, points=[])
    h = sd * len(clean)**(-.2)
    if h <= 0 or not math.isfinite(h) or h < 1e-300:
        raise ValueError('Unsupported bandwidth')
    lo, hi = min(clean)-3*h, max(clean)+3*h
    grid = [lo+(hi-lo)*i/(points-1) for i in range(points)]
    density = [(x, math.fsum(math.exp(-.5*((x-v)/h)**2) if abs((x-v)/h)<40 else 0.0 for v in clean)/(len(clean)*h*math.sqrt(2*math.pi))) for x in grid]
    return dict(bandwidth=h, points=density)


def kendall_tau_b(x,y):
    describe(x); describe(y)
    if len(x)!=len(y):
        raise ValueError('Paired observations require equal lengths')
    pairs = [(a,b) for a,b in zip(x,y) if a is not None and b is not None]
    if len(pairs)>2000:
        raise ValueError('Kendall pair budget exceeded')
    c=d=tx=ty=0
    for i,(a,b) in enumerate(pairs):
        for j in range(i):
            u,v=pairs[j]
            if a==u and b==v: continue
            if a==u: tx+=1
            elif b==v: ty+=1
            elif (a>u)==(b>v): c+=1
            else: d+=1
    den=math.sqrt((c+d+tx)*(c+d+ty))
    return dict(n=len(pairs), excluded=len(x)-len(pairs), tau_b=(c-d)/den if den else None)
