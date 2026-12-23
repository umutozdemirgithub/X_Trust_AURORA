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
