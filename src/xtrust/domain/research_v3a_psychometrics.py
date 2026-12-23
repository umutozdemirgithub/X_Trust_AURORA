"""Item-total correlation excluding the item itself."""
import numpy as np
from scipy.stats import pearsonr
from .research_common import matrix
def corrected_item_total_correlations(values):
    x=matrix(values,min_rows=3,min_cols=3)
    out=[]
    for i in range(x.shape[1]):
        a=x[:,i]; b=np.delete(x,i,axis=1).sum(axis=1)
        if np.ptp(a)==0 or np.ptp(b)==0: raise ValueError('Constant item or rest score')
        r=pearsonr(a,b)
        out.append(dict(item=i,correlation=float(r.statistic),p_value=float(r.pvalue)))
    return dict(n=len(x),items=out)
CONTRACTS={'corrected_item_total_correlations':('values',)}
MATRIX={('corrected_item_total_correlations','values')}
SPECS={}
