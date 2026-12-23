"""Complete-case inter-rater reliability and binary item diagnostics."""
import numpy as np
from .research_agreement import _matrix


def cohen_kappa(first, second):
    """Unweighted nominal agreement; paired independent subjects."""
    a, b = list(first), list(second)
    if len(a) != len(b) or len(a) < 2:
        raise ValueError('Equal paired samples required')
    if any(not isinstance(x, str) or not x.strip() for x in a+b):
        raise ValueError('Nonempty categorical labels required')
    labels = sorted(set(a+b))
    index = {v:i for i,v in enumerate(labels)}
    table = np.zeros((len(labels),len(labels)), dtype=int)
    for x,y in zip(a,b):
        table[index[x],index[y]] += 1
    p = table / len(a)
    observed = float(np.trace(p))
    expected = float(p.sum(axis=0) @ p.sum(axis=1))
    if expected >= 1:
        raise ValueError('Kappa undefined for degenerate marginals')
    return {'n':len(a),'labels':labels,'table':table.tolist(),'observed_agreement':observed,
            'expected_agreement':expected,'kappa':(observed-expected)/(1-expected),
            'limitations':['Unweighted nominal agreement','Independent subjects assumed']}


def binary_item_analysis(values):
    """CTT difficulty, corrected item-total correlation and KR-20."""
    a = _matrix(values)
    if a.shape[1] < 2 or not np.isin(a,[0,1]).all():
        raise ValueError('At least two binary items required')
    total = a.sum(axis=1)
    variance = float(total.var())
    if variance <= 0:
        raise ValueError('Total score variance must be positive')
    p = a.mean(axis=0)
    k = a.shape[1]
    correlations = []
    for j in range(k):
        rest = total-a[:,j]
        correlations.append(float(np.corrcoef(a[:,j],rest)[0,1]) if a[:,j].std()>0 and rest.std()>0 else None)
    return {'n':len(a),'items':k,'difficulty':p.tolist(),'corrected_item_total':correlations,
            'kr20':float(k/(k-1)*(1-np.sum(p*(1-p))/variance)),
            'limitations':['Binary consistently keyed complete items only','Reliability is not validity','Undefined correlations reported as null']}
