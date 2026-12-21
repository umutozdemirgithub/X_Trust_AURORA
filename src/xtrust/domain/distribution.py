"""Bounded, pure distribution and paired association primitives."""
import math
import statistics
from .descriptive import describe


def distribution(values, bins=10):
    summary = describe(values)
    if type(bins) is not int or not 1 <= bins <= 256:
        raise ValueError('Invalid bin count')
    ordered = sorted(x for x in values if x is not None)
    if not ordered:
        return dict(edges=[], counts=[], ecdf=[], mad=None, z_outliers=None)
    lo, hi = ordered[0], ordered[-1]
    counts = [0] * (bins if hi != lo else 1)
    edges = [lo + (hi-lo)*i/bins for i in range(bins+1)] if hi != lo else [lo, hi]
    for x in ordered:
        index = min(bins-1, int((x-lo)/(hi-lo)*bins)) if hi != lo else 0
        counts[index] += 1
    ecdf = [(x, (i+1)/len(ordered)) for i,x in enumerate(ordered) if i+1 == len(ordered) or ordered[i+1] != x]
    med = summary['median']
    sd = summary['sample_std']
    return dict(edges=edges, counts=counts, ecdf=ecdf,
                mad=statistics.median(abs(x-med) for x in ordered),
                z_outliers=sum(abs((x-summary['mean'])/sd)>3 for x in ordered) if sd else None)


def association(x, y):
    describe(x); describe(y)
    if len(x) != len(y):
        raise ValueError('Paired observations require equal lengths')
    pairs = [(a,b) for a,b in zip(x,y) if a is not None and b is not None]
    n = len(pairs)
    result = dict(n=n, excluded=len(x)-n, pearson=None, spearman=None)
    if n < 2:
        return result
    a,b = zip(*pairs)
    if min(a)==max(a) or min(b)==max(b):
        return result
    def ranks(seq):
        order = sorted(range(n), key=seq.__getitem__)
        out = [0.0]*n
        i=0
        while i<n:
            j=i+1
            while j<n and seq[order[j]]==seq[order[i]]:
                j+=1
            for k in range(i,j): out[order[k]]=(i+j+1)/2
            i=j
        return out
    result.update(pearson=statistics.correlation(a,b), spearman=statistics.correlation(ranks(a),ranks(b)))
    return result
