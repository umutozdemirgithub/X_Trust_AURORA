"""Cluster-aware inference for independent clusters."""
import numpy as np
from scipy.stats import t
from .research_common import vector,labels,same_length,confidence
def cluster_robust_mean(values,groups,confidence_level=.95):
    x=vector(values,minimum=4)
    g,names=labels(groups,minimum_groups=3)
    same_length(x,g)
    c=confidence(confidence_level)
    n=len(x); k=len(names); m=float(x.mean())
    scores=np.bincount(g,weights=x-m,minlength=k)
    se=float(np.sqrt(k/(k-1)*np.dot(scores,scores)/n**2))
    if se<=0: raise ValueError('Zero cluster-level standard error')
    q=float(t.ppf((1+c)/2,k-1))
    return dict(estimate=m,standard_error=se,clusters=k,n=n,confidence_interval=[m-q*se,m+q*se],confidence_level=c,assumption='independent clusters; asymptotic cluster-robust inference')
CONTRACTS={'cluster_robust_mean':('values','groups')}
CATEGORICAL={('cluster_robust_mean','groups')}
SPECS={}
