"""Bounded diagnostics, independent of production authorization."""
import numpy as np
from scipy import stats
from .advanced_science import _matrix
from .scientific_inference import _sample

def zero_mass(values):
    x=np.asarray(_sample(values)); return {'zero_fraction':float(np.mean(x==0)), 'n':len(x)}

def separability(rows, labels):
    x=_matrix(rows); y=np.asarray(labels)
    if y.ndim!=1 or len(y)!=len(x): raise ValueError('Label mismatch')
    classes=np.unique(y)
    if not 2<=len(classes)<len(x): raise ValueError('Invalid class count')
    grand=x.mean(axis=0); between=0.; within=0.
    for c in classes:
        g=x[y==c]; center=g.mean(axis=0); between+=len(g)*np.sum((center-grand)**2); within+=np.sum((g-center)**2)
    if within<=0: raise ValueError('Zero within-class dispersion')
    return float((between/(len(classes)-1))/(within/(len(x)-len(classes))))

def format_audit(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=10000 or any(not isinstance(v,str) for v in values): raise ValueError('Bounded strings required')
    return {'blank':sum(not v.strip() for v in values),'outer_whitespace':sum(v!=v.strip() for v in values),'replacement_character':sum('\ufffd' in v for v in values)}

def range_audit(values, lower, upper):
    x=np.asarray(_sample(values));
    if not np.isfinite([lower,upper]).all() or lower>upper: raise ValueError('Invalid bounds')
    return {'below':int(np.sum(x<lower)),'above':int(np.sum(x>upper)),'n':len(x)}

METHODS=('Zero mass','Class separability','Format audit','Range audit')
def preview(method):
    calls={'Zero mass':lambda:zero_mass([0,0,1,2]),'Class separability':lambda:separability([[0,1],[1,0],[9,10],[10,9]],[0,0,1,1]),'Format audit':lambda:format_audit([' a','b','']), 'Range audit':lambda:range_audit([0,1,2,3],1,2)}
    return {'method':method,'result':str(calls[method]()),'note':'Synthetic diagnostic only; production blocked'}
