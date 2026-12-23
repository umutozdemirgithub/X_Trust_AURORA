"""Regression diagnostics for paired numeric observations."""
import numpy as np
from scipy import stats
from .research_common import vector,same_length,positive_spread,confidence
def simple_linear_inference(predictor,target,confidence_level=.95):
    x,y=vector(predictor,minimum=3),vector(target,minimum=3)
    same_length(x,y)
    positive_spread(x)
    positive_spread(y)
    c=confidence(confidence_level)
    r=stats.linregress(x,y)
    m=float(stats.t.ppf((1+c)/2,len(x)-2)*r.stderr)
    return dict(n=len(x),slope=float(r.slope),intercept=float(r.intercept),r_squared=float(r.rvalue**2),p_value=float(r.pvalue),slope_ci=[float(r.slope-m),float(r.slope+m)],confidence_level=c)
CONTRACTS={'simple_linear_inference':('predictor','target')}
SPECS={}
