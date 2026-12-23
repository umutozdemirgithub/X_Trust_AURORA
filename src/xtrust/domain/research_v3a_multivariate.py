"""Principal component analysis of standardized training features."""
import numpy as np
from .research_common import matrix
def standardized_pca(rows):
    x=matrix(rows,min_rows=3,min_cols=2)
    s=x.std(axis=0,ddof=1)
    if np.any(s==0): raise ValueError('Constant feature')
    z=(x-x.mean(axis=0))/s
    _,d,v=np.linalg.svd(z,full_matrices=False)
    e=d*d/(len(x)-1)
    return dict(n=len(x),eigenvalues=e.tolist(),explained_variance_ratio=(e/e.sum()).tolist(),components=v.tolist())
CONTRACTS={'standardized_pca':('rows',)}
MATRIX={('standardized_pca','rows')}
SPECS={}


def cluster_silhouette_diagnostic(rows,groups):
    from sklearn.metrics import silhouette_score
    from .research_common import labels,same_length
    x=matrix(rows,min_rows=3,min_cols=2,max_rows=5000)
    g,names=labels(groups)
    same_length(x,g)
    if len(names)>=len(x): raise ValueError('Fewer clusters than observations required')
    return dict(n=len(x),clusters=len(names),silhouette=float(silhouette_score(x,g)),metric='euclidean',assumption='features on comparable scales')
CONTRACTS['cluster_silhouette_diagnostic']=('rows','groups')
MATRIX.add(('cluster_silhouette_diagnostic','rows'))
CATEGORICAL={('cluster_silhouette_diagnostic','groups')}
