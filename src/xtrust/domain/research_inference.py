"""Independent-sample inference and diagnostic methods; complete finite data only."""
import numpy as np
from scipy import stats
from .research_quality import _vector


def two_sample_inference(first, second, method='welch', confidence=.95):
    a,b=_vector(first,2),_vector(second,2)
    if not 0 < confidence < 1: raise ValueError('Invalid confidence')
    va,vb=a.var(ddof=1),b.var(ddof=1)
    if method not in ('welch','student'): raise ValueError('Unknown method')
    pooled=((len(a)-1)*va+(len(b)-1)*vb)/(len(a)+len(b)-2)
    if pooled<=0: raise ValueError('Positive pooled variance required')
    if method=='welch':
        x,y=va/len(a),vb/len(b)
        se=np.sqrt(x+y); df=(x+y)**2/(x*x/(len(a)-1)+y*y/(len(b)-1))
    else:
        se=np.sqrt(pooled*(1/len(a)+1/len(b))); df=len(a)+len(b)-2
    diff=float(a.mean()-b.mean()); t=diff/se; q=stats.t.ppf((1+confidence)/2,df)
    return {'method':method,'difference':diff,'statistic':float(t),'df':float(df),'p_value':float(2*stats.t.sf(abs(t),df)), 'ci':[float(diff-q*se),float(diff+q*se)],'cohen_d':float(diff/np.sqrt(pooled)), 'limitations':['Independent observations assumed','Student requires equal population variances','CI refers to mean difference']}


def rank_comparison(first, second):
    a,b=_vector(first,2),_vector(second,2)
    r=stats.mannwhitneyu(a,b,alternative='two-sided',method='asymptotic')
    return {'u':float(r.statistic),'p_value':float(r.pvalue),'rank_biserial':float(2*r.statistic/(len(a)*len(b))-1),'limitations':['Independent samples','Asymptotic tie-corrected test; not generally a median test']}


def variance_diagnostics(groups):
    samples=[_vector(g,2) for g in groups]
    if len(samples)<2: raise ValueError('At least two groups required')
    out={}
    for name,center in [('levene','mean'),('brown_forsythe','median')]:
        deviations=[np.abs(g-(g.mean() if center=='mean' else np.median(g))) for g in samples]
        if sum(np.sum((d-d.mean())**2) for d in deviations)<=0: raise ValueError('Degenerate deviations')
        r=stats.levene(*samples,center=center); out[name]={'statistic':float(r.statistic),'p_value':float(r.pvalue)}
    return out


def paired_inference(first, second, confidence=.95):
    a,b=_vector(first,2),_vector(second,2)
    if a.shape!=b.shape or not 0<confidence<1: raise ValueError('Invalid paired data or confidence')
    d=a-b; sd=d.std(ddof=1)
    if sd<=0: raise ValueError('Positive difference variance required')
    se=sd/np.sqrt(len(d)); t=d.mean()/se; q=stats.t.ppf((1+confidence)/2,len(d)-1)
    return {'difference':float(d.mean()),'statistic':float(t),'df':len(d)-1,'p_value':float(2*stats.t.sf(abs(t),len(d)-1)), 'ci':[float(d.mean()-q*se),float(d.mean()+q*se)],'cohen_dz':float(d.mean()/sd)}
