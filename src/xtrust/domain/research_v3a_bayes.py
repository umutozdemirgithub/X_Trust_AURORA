"""Conjugate Bayesian inference for normal observations with known variance."""
import math
from scipy.stats import norm
from .research_common import vector,real,confidence
def normal_known_variance_posterior(values, observation_sd, prior_mean=0., prior_sd=1., credible_level=.95):
    x=vector(values)
    s=real(observation_sd,'observation_sd',positive=True)
    p=real(prior_sd,'prior_sd',positive=True)
    m=real(prior_mean,'prior_mean')
    c=confidence(credible_level)
    variance=1/(1/p**2+len(x)/s**2)
    mean=variance*(m/p**2+float(x.sum())/s**2)
    sd=math.sqrt(variance)
    z=float(norm.ppf((1+c)/2))
    return dict(n=len(x),posterior_mean=mean,posterior_sd=sd,credible_level=c,credible_interval=[mean-z*sd,mean+z*sd])
CONTRACTS={'normal_known_variance_posterior':('values',)}
SPECS={}


def binary_brier_score(probabilities,target):
    import numpy as np
    from .research_common import same_length
    p,y=vector(probabilities),vector(target)
    same_length(p,y)
    if np.any((p<0)|(p>1)) or not set(y)<={0.,1.}: raise ValueError('Probabilities and binary target required')
    return dict(n=len(y),brier_score=float(np.mean((p-y)**2)),scope='provided predictions; out-of-sample provenance not established')
CONTRACTS['binary_brier_score']=('probabilities','target')
