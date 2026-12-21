"""Bounded numerical diagnostics; no production authorization."""
import numpy as np
from scipy import stats
from sklearn.metrics import silhouette_score
from sklearn.cluster import KMeans
from .advanced_science import _matrix
from .scientific_inference import _sample


def feature_target(rows):
    x=_matrix(rows)
    if x.shape[1]<2 or np.any(np.ptp(x,axis=0)==0):
        raise ValueError('Nonconstant features and target required')
    return [float(stats.pearsonr(x[:,i],x[:,-1]).statistic) for i in range(x.shape[1]-1)]


def cluster_tendency(rows, k=2):
    x=_matrix(rows)
    if type(k) is not int or not 2<=k<len(x)<=2000 or len(np.unique(x,axis=0))<k:
        raise ValueError('Invalid clustering design')
    labels=KMeans(n_clusters=k,n_init=10,random_state=42).fit_predict(x)
    return float(silhouette_score(x,labels))


def stationarity_screen(values):
    x=np.asarray(_sample(values),dtype=float)
    if len(x)<8 or np.ptp(x)==0: raise ValueError('Nonconstant series of at least eight observations required')
    a,b=np.array_split(x,2)
    return {'first_mean':float(a.mean()),'second_mean':float(b.mean()),'mean_shift':float(b.mean()-a.mean()),'note':'Descriptive screen, not a unit-root test'}


def image_profile(pixels):
    x=np.asarray(pixels,dtype=float)
    if x.ndim!=3 or x.shape[2]!=3 or not 0<x.size<=3000000 or not np.isfinite(x).all() or np.any((x<0)|(x>255)):
        raise ValueError('Bounded RGB array required')
    return {'height':x.shape[0],'width':x.shape[1],'rgb_mean':x.mean(axis=(0,1)).tolist()}

METHODS=('Feature target correlation','Cluster silhouette','Stationarity screen','RGB profile')
def preview(method):
    calls={'Feature target correlation':lambda:feature_target([[1,2],[2,4],[3,6]]),'Cluster silhouette':lambda:cluster_tendency([[0,0],[0,1],[1,0],[10,10],[10,11],[11,10]]),'Stationarity screen':lambda:stationarity_screen(list(range(10))),'RGB profile':lambda:image_profile([[[10,20,30]]])}
    return {'method':method,'result':str(calls[method]()),'note':'Synthetic demonstration; production blocked'}
