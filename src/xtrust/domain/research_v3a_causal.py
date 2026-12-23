"""Overlap diagnostics; no causal identification is asserted."""
import numpy as np
from .research_common import vector,same_length,real
def propensity_overlap_diagnostic(propensity,treatment,threshold=.05):
    p=vector(propensity); a=vector(treatment)
    same_length(p,a)
    e=real(threshold,'threshold',minimum=0,maximum=.5,open_interval=True)
    if np.any((p<=0)|(p>=1)) or set(a)!={0.,1.}: raise ValueError('Interior probabilities and both treatment groups required')
    def ess(q):
        w=q.min()/q
        return float(w.sum()**2/np.dot(w,w))
    return dict(n=len(p),outside_overlap_count=int(((p<e)|(p>1-e)).sum()),threshold=e,treated_ess=ess(p[a==1]),control_ess=ess(1-p[a==0]),causal_identification=False)
CONTRACTS={'propensity_overlap_diagnostic':('propensity','treatment')}
SPECS={}


def iptw_hajek_estimate(propensity,treatment,target):
    p,a,y=vector(propensity),vector(treatment),vector(target)
    same_length(p,a,y)
    if np.any((p<=0)|(p>=1)) or set(a)!={0.,1.}: raise ValueError('Interior probabilities and both treatment groups required')
    q1=p[a==1]; q0=1-p[a==0]
    w1=q1.min()/q1; w0=q0.min()/q0
    m1=float(np.average(y[a==1],weights=w1)); m0=float(np.average(y[a==0],weights=w0))
    return dict(estimate=m1-m0,treated_mean=m1,control_mean=m0,n=len(y),estimand='ATE under identification assumptions',causal_identification=False,assumptions=['exchangeability','positivity','consistency','valid propensity model'],uncertainty='not estimated')
CONTRACTS['iptw_hajek_estimate']=('propensity','treatment','target')


def weighted_survey_mean(values,weights):
    x,w=vector(values),vector(weights)
    same_length(x,w)
    if np.any(w<=0): raise ValueError('Positive survey weights required')
    w=w/w.max()
    w=w/w.sum()
    return dict(estimate=float(np.dot(x,w)),kish_effective_n=float(1/np.dot(w,w)),n=len(x),uncertainty='requires sampling design; not estimated')
CONTRACTS['weighted_survey_mean']=('values','weights')
