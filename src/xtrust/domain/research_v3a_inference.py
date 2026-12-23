"""Independent-sample inference with explicit uncertainty."""
import math
from scipy import stats
from .research_common import vector, confidence

def welch_mean_difference(first, second, confidence_level=.95):
    a,b=vector(first),vector(second)
    c=confidence(confidence_level)
    u,v=a.var(ddof=1)/len(a),b.var(ddof=1)/len(b)
    if u+v<=0:
        raise ValueError('Zero standard error')
    df=float((u+v)**2/(u*u/(len(a)-1)+v*v/(len(b)-1)))
    se=math.sqrt(u+v)
    d=float(a.mean()-b.mean())
    t=d/se
    margin=float(stats.t.ppf((1+c)/2,df))*se
    return dict(estimate=d, standard_error=se, degrees_of_freedom=df, statistic=t,
                p_value=float(2*stats.t.sf(abs(t),df)), confidence_level=c,
                confidence_interval=[d-margin,d+margin], n_first=len(a),n_second=len(b))

CONTRACTS={'welch_mean_difference':('first','second')}
SPECS={}


def paired_wilcoxon_inference(first,second):
    from .research_common import same_length
    a,b=vector(first),vector(second)
    same_length(a,b)
    if not any(a-b): raise ValueError('All paired differences zero')
    r=stats.wilcoxon(a,b,alternative='two-sided',zero_method='wilcox')
    return dict(n=len(a),statistic=float(r.statistic),p_value=float(r.pvalue),assumption='independent pairs; symmetric difference distribution')
CONTRACTS['paired_wilcoxon_inference']=('first','second')
