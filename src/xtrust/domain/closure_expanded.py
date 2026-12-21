"""Bounded scientific kernels and synthetic qualification fixtures."""
import numpy as np
from scipy import stats
from .advanced_science import correlation, pca, robust_scores, spectrum
from .extended_science import vif, autocorrelation

def sample(values):
    x=np.asarray(values,dtype=float)
    if x.ndim!=1 or not 3<=x.size<=10000 or not np.isfinite(x).all():
        raise ValueError('Invalid finite sample')
    return x

def shape(values):
    x=sample(values)
    if np.ptp(x)==0: raise ValueError('Constant sample')
    return dict(skew=float(stats.skew(x,bias=False)), kurtosis=float(stats.kurtosis(x,bias=False)), zero_fraction=float(np.mean(x==0)))

def imbalance(labels):
    if not isinstance(labels,list) or not 2<=len(labels)<=10000 or any(type(v) is not str or not v for v in labels): raise ValueError('Invalid labels')
    classes, counts=np.unique(labels,return_counts=True)
    return dict(counts=dict(zip(classes.tolist(),counts.tolist())), ratio=float(max(counts)/min(counts)))

def temporal_gaps(values):
    x=sample(values); d=np.diff(x)
    if np.any(d<=0): raise ValueError('Strictly increasing timestamps required')
    median=float(np.median(d))
    return dict(median_interval=median,gap_indices=np.flatnonzero(d>1.5*median).tolist())

def quasi_constant(values, threshold=.95):
    x=sample(values)
    if not .5<threshold<=1: raise ValueError('Invalid threshold')
    fraction=float(np.max(np.unique(x,return_counts=True)[1])/len(x))
    return dict(dominant_fraction=fraction,flag=fraction>=threshold)

def text_profile(documents):
    if not isinstance(documents,list) or not 1<=len(documents)<=1000 or any(type(d) is not str or len(d)>10000 for d in documents): raise ValueError('Invalid corpus')
    tokens=[t for d in documents for t in d.casefold().split()]
    return dict(documents=len(documents),tokens=len(tokens),vocabulary=len(set(tokens)),empty=sum(not d.strip() for d in documents))

def leakage_overlap(train,test):
    if not all(isinstance(x,list) and len(x)<=10000 and all(type(v) is str for v in x) for x in (train,test)): raise ValueError('Invalid identifiers')
    return dict(overlap_count=len(set(train)&set(test)), diagnostic_only=True)

METHODS=('Shape statistics','Class balance','Temporal gaps','Quasi constant','Text statistics','ID overlap','Rank correlation','PCA projection','VIF diagnostics','Robust outliers','Autocorrelation','Welch spectrum')
def preview(method):
    rows=[[i,i*i+1,(-1)**i] for i in range(1,17)]
    calls={'Shape statistics':lambda:shape([0,1,2,3,9]),'Class balance':lambda:imbalance(['a','a','b']), 'Temporal gaps':lambda:temporal_gaps([0,1,2,6,7]),'Quasi constant':lambda:quasi_constant([1]*19+[2]),'Text statistics':lambda:text_profile(['a b','b c']), 'ID overlap':lambda:leakage_overlap(['a','b'],['b','c']), 'Rank correlation':lambda:correlation(rows,'spearman'),'PCA projection':lambda:pca(rows),'VIF diagnostics':lambda:vif(rows),'Robust outliers':lambda:robust_scores(rows),'Autocorrelation':lambda:autocorrelation(list(range(32)),5),'Welch spectrum':lambda:spectrum(np.sin(np.arange(128)).tolist(),10,segment=32)}
    if method not in calls: raise ValueError('Unknown method')
    return dict(method=method,result=str(calls[method]()),note='Synthetic fixture only; no production authorization')
