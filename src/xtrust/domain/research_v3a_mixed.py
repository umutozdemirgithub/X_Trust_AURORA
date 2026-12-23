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


def moderation_ols(predictor,moderator,target,confidence_level=.95):
    from .research_common import condition_ok
    x,z,y=vector(predictor,minimum=6),vector(moderator,minimum=6),vector(target,minimum=6)
    same_length(x,z,y)
    c=confidence(confidence_level)
    x=x-x.mean(); z=z-z.mean()
    a=np.column_stack((np.ones(len(x)),x,z,x*z))
    condition_ok(a)
    beta=np.linalg.lstsq(a,y,rcond=None)[0]
    df=len(y)-4
    residual=y-a@beta
    # SVD of the design avoids squaring its condition number.
    _,singular,v=np.linalg.svd(a,full_matrices=False)
    covariance=(v.T/singular**2)@v*(residual@residual/df)
    se=np.sqrt(np.maximum(0,np.diag(covariance)))
    if se[3]<=0: raise ValueError('Interaction standard error undefined')
    q=float(t.ppf((1+c)/2,df))
    return dict(coefficients=beta.tolist(),interaction=float(beta[3]),interaction_ci=[float(beta[3]-q*se[3]),float(beta[3]+q*se[3])],p_value=float(2*t.sf(abs(beta[3]/se[3]),df)),confidence_level=c,n=len(y),assumption='independent homoskedastic errors')
CONTRACTS['moderation_ols']=('predictor','moderator','target')
