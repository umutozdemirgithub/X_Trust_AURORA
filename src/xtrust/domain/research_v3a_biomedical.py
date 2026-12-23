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
