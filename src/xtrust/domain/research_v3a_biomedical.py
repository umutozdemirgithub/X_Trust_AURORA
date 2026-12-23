"""Diagnostic accuracy for binary paired observations."""
from scipy.stats import binomtest
from .research_common import vector,same_length,confidence
def diagnostic_accuracy_binary(reference,predicted,confidence_level=.95):
    a,b=vector(reference),vector(predicted)
    same_length(a,b)
    c=confidence(confidence_level)
    if not set(a)<= {0.,1.} or not set(b)<= {0.,1.}: raise ValueError('Binary observations required')
    tp=int(((a==1)&(b==1)).sum()); tn=int(((a==0)&(b==0)).sum())
    fp=int(((a==0)&(b==1)).sum()); fn=int(((a==1)&(b==0)).sum())
    if not (tp+fn and tn+fp): raise ValueError('Both reference classes required')
    def interval(k,n):
        r=binomtest(k,n).proportion_ci(confidence_level=c,method='exact')
        return [float(r.low),float(r.high)]
    return dict(tp=tp,tn=tn,fp=fp,fn=fn,sensitivity=tp/(tp+fn),specificity=tn/(tn+fp),sensitivity_ci=interval(tp,tp+fn),specificity_ci=interval(tn,tn+fp),confidence_level=c)
CONTRACTS={'diagnostic_accuracy_binary':('reference','predicted')}
TARGET_BINDINGS={('diagnostic_accuracy_binary','reference')}
SPECS={}


def egger_small_study_test(estimates,standard_errors):
    import numpy as np
    from scipy.stats import linregress,t
    from .research_common import positive_spread
    y,s=vector(estimates,minimum=10),vector(standard_errors,minimum=10)
    same_length(y,s)
    if np.any(s<=0): raise ValueError('Positive standard errors required')
    positive_spread(1/s)
    r=linregress(1/s,y/s)
    if r.intercept_stderr<=0: raise ValueError('Intercept uncertainty undefined')
    return dict(n=len(y),intercept=float(r.intercept),standard_error=float(r.intercept_stderr),p_value=float(2*t.sf(abs(r.intercept/r.intercept_stderr),len(y)-2)),interpretation='small-study effects; not proof of publication bias')
CONTRACTS['egger_small_study_test']=('estimates','standard_errors')


def exponential_failure_rate(durations,events,confidence_level=.95):
    import numpy as np
    from scipy.stats import chi2
    x,e=vector(durations),vector(events)
    same_length(x,e)
    c=confidence(confidence_level)
    if np.any(x<=0) or not set(e)<={0.,1.}: raise ValueError('Positive exposure and binary events required')
    k=int(e.sum()); exposure=float(x.sum()); alpha=1-c
    return dict(events=k,exposure=exposure,rate=k/exposure,confidence_interval=[float(chi2.ppf(alpha/2,2*k)/(2*exposure)) if k else 0.,float(chi2.ppf(1-alpha/2,2*(k+1))/(2*exposure))],assumption='constant hazard; independent noninformative censoring',confidence_level=c)
CONTRACTS['exponential_failure_rate']=('durations','events')


def fixed_effect_meta_analysis(estimates,standard_errors,confidence_level=.95):
    import numpy as np
    from scipy.stats import norm,chi2
    y,s=vector(estimates),vector(standard_errors)
    same_length(y,s)
    c=confidence(confidence_level)
    if np.any(s<=0): raise ValueError('Positive standard errors required')
    w=(s.min()/s)**2
    m=float(np.average(y,weights=w))
    se=float(s.min()/np.sqrt(w.sum()))
    q=float(np.sum(((y-m)/s)**2))
    df=len(y)-1
    z=float(norm.ppf((1+c)/2))
    return dict(estimate=m,standard_error=se,confidence_interval=[m-z*se,m+z*se],q=q,heterogeneity_p=float(chi2.sf(q,df)),i_squared=max(0.,1-df/q) if q>0 else 0.,studies=len(y),assumption='independent estimates of a common effect')
CONTRACTS['fixed_effect_meta_analysis']=('estimates','standard_errors')
