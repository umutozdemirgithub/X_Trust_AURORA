"""Explicit hypothesis-family adjustments, independent of dataset access."""
import numpy as np


def adjust_pvalues(pvalues, method='holm', alpha=0.05):
    """Adjust one explicitly supplied family; preserve original hypothesis order."""
    p = np.asarray(pvalues, dtype=float)
    if p.ndim != 1 or not 0 < p.size <= 100000 or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError('Expected a nonempty finite probability vector')
    if not 0 < alpha < 1:
        raise ValueError('Invalid alpha')
    n = p.size
    order = np.argsort(p, kind='stable')
    ranked = p[order]
    if method == 'bonferroni':
        corrected = ranked*n
    elif method == 'holm':
        corrected = np.maximum.accumulate(ranked*np.arange(n, 0, -1))
    elif method == 'hochberg':
        # Step-up Hochberg: valid under independence or nonnegative dependence (Sarkar 1998).
        corrected = np.minimum.accumulate((ranked*np.arange(n, 0, -1))[::-1])[::-1]
    elif method == 'bh':
        corrected = np.minimum.accumulate((ranked*n/np.arange(1,n+1))[::-1])[::-1]
    elif method == 'by':
        corrected = np.minimum.accumulate((ranked*n*np.sum(1/np.arange(1,n+1))/np.arange(1,n+1))[::-1])[::-1]
    else:
        raise ValueError('Unsupported adjustment')
    adjusted = np.empty(n)
    adjusted[order] = np.clip(corrected,0,1)
    return {'method':method,'alpha':alpha,'family_size':int(n),'raw':p.tolist(),'adjusted':adjusted.tolist(),'reject':(adjusted<=alpha).tolist(),'control':'FWER' if method in ('holm','bonferroni','hochberg') else 'FDR','dependence':'independence or PRDS' if method=='bh' else 'independence or nonnegative dependence' if method=='hochberg' else 'arbitrary dependence'}
