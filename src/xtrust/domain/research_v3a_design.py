"""Prospective precision planning."""
import math
from scipy.stats import norm
from .research_common import real, confidence
def proportion_precision_sample_size(margin, anticipated_proportion=.5, confidence_level=.95):
    e=real(margin,'margin',minimum=0,maximum=1,open_interval=True)
    p=real(anticipated_proportion,'proportion',minimum=0,maximum=1,open_interval=True)
    c=confidence(confidence_level)
    return dict(sample_size=math.ceil(norm.ppf((1+c)/2)**2*p*(1-p)/e**2), confidence_level=c, margin=e, assumption='simple random sampling; normal approximation')
CONTRACTS={}
DESIGN_METHODS={'proportion_precision_sample_size'}
SPECS={}
