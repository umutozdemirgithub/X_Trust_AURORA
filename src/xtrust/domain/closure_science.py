"""Bounded synthetic qualification methods; no production access."""
import numpy as np
from scipy import signal
from .advanced_science import _matrix
from .scientific_inference import _sample


def seasonality(values, period):
    x = _sample(values)
    if type(period) is not int or not 2 <= period <= len(x)//3 or len(x)>10000:
        raise ValueError('At least three complete periods required')
    t = np.arange(len(x)); slope, intercept = np.polyfit(t,x,1)
    residual = x-(slope*t+intercept)
    seasonal = np.array([residual[i::period].mean() for i in range(period)])
    seasonal -= seasonal.mean()
    return {'period':period,'seasonal':seasonal.tolist(),'slope':float(slope), 'note':'Linear detrending; additive descriptive estimate'}


def morlet_cwt(values, scales, fs=1.0):
    x = _sample(values)
    if len(x)>4096 or not isinstance(scales,(list,tuple)) or not 1<=len(scales)<=32 or not np.isfinite(fs) or fs<=0:
        raise ValueError('Invalid CWT budget or sample rate')
    if any(type(s) not in (int,float) or not np.isfinite(s) or not 1<=s<=len(x)/12 for s in scales):
        raise ValueError('Invalid scale')
    power=[]
    for s in scales:
        t=np.arange(-int(np.ceil(6*s)),int(np.ceil(6*s))+1)/s
        w=(np.exp(6j*t)-np.exp(-18))*np.exp(-t*t/2)/(np.pi**.25*np.sqrt(s))
        power.append((abs(signal.fftconvolve(x,np.conj(w[::-1]),mode='same'))**2).tolist())
    return {'power':power,'frequency_hz':[6*fs/(2*np.pi*s) for s in scales], 'note':'Morlet w0=6; zero padding; edge coefficients unreliable'}


def standardized_drift(reference, current):
    a,b=_matrix(reference),_matrix(current)
    if a.shape[1]!=b.shape[1]: raise ValueError('Feature mismatch')
    sd=a.std(axis=0,ddof=1)
    if np.any(sd==0): raise ValueError('Constant reference feature')
    return ((b.mean(axis=0)-a.mean(axis=0))/sd).tolist()


def synthetic_extra(method):
    if method=='Seasonality': r=seasonality([float(i%4) for i in range(40)],4)
    elif method=='Morlet CWT':
        r=morlet_cwt(np.sin(np.arange(128)*.5).tolist(),[2,4,8]); r={'frequency_hz':r['frequency_hz'],'peak_power':[max(p) for p in r['power']], 'note':r['note']}
    elif method=='Mean drift': r=standardized_drift([[1],[2],[3]],[[2],[3],[4]])
    elif method in ('Isolation Forest','LOF'):
        r=anomaly_detection([[float(i),float(i%3)] for i in range(20)]+[[1000.,1000.]], 'isolation-forest' if method=='Isolation Forest' else 'lof',5)
    elif method=='Missingness': r=missingness_profile([[1,None],[None,2],[3,4]])
    elif method=='t-SNE':
        r=latent_tsne([[float(i),float(i%3)] for i in range(20)])
    elif method=='KS drift': r=distribution_drift(list(range(20)),list(range(20,40)))
    elif method=='Fairness rates': r=fairness_rates([1,0,1,0],[1,0,0,0],['A','A','B','B'])
    else: raise ValueError('Unknown synthetic method')
    return {'method':method,'result':str(r),'note':'Synthetic only; descriptive, not a production decision'}


def anomaly_detection(rows, method='isolation-forest', neighbors=10):
    """In-sample exploratory scores, not a validated anomaly classifier."""
    x = _matrix(rows)
    if not 5 <= len(x) <= 2000 or np.any(np.ptp(x, axis=0)==0):
        raise ValueError('5–2000 rows and nonconstant features required')
    from sklearn.ensemble import IsolationForest
    from sklearn.neighbors import LocalOutlierFactor
    if method == 'isolation-forest':
        model = IsolationForest(n_estimators=100, random_state=42, n_jobs=1)
        model.fit(x)
        scores = -model.score_samples(x)
    elif method == 'lof':
        if type(neighbors) is not int or not 2 <= neighbors < len(x):
            raise ValueError('Invalid neighbor count')
        x = (x-x.mean(axis=0))/x.std(axis=0)
        model = LocalOutlierFactor(n_neighbors=neighbors, n_jobs=1)
        model.fit_predict(x)
        scores = -model.negative_outlier_factor_
    else:
        raise ValueError('Unknown anomaly method')
    if not np.isfinite(scores).all(): raise ValueError('Undefined scores')
    return {'scores':scores.tolist(),'method':method,'note':'Larger scores indicate unusual observations; exploratory in-sample scores only'}


def missingness_profile(rows):
    if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=10000 or not isinstance(rows[0],(list,tuple)) or not 1<=len(rows[0])<=64:
        raise ValueError('Invalid table')
    width=len(rows[0])
    if any(not isinstance(r,(list,tuple)) or len(r)!=width or any(v is not None and (type(v) not in (int,float) or not np.isfinite(v)) for v in r) for r in rows):
        raise ValueError('Rectangular finite numeric table with None markers required')
    mask=np.array([[v is None for v in r] for r in rows],dtype=bool)
    return {'column_missing_counts':mask.sum(axis=0).tolist(),'complete_rows':int((~mask.any(axis=1)).sum()),'note':'Descriptive missingness only; cannot establish MCAR, MAR or MNAR'}


def latent_tsne(rows, perplexity=5):
    """Exploratory embedding, not a fitted out-of-sample transform."""
    x = _matrix(rows)
    if not 8 <= len(x) <= 500 or type(perplexity) not in (int,float) or not 2 <= perplexity < len(x) or np.any(x.std(axis=0)==0):
        raise ValueError('Invalid embedding dimensions or perplexity')
    from sklearn.manifold import TSNE
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        y = TSNE(n_components=2, perplexity=perplexity, random_state=42, init='random', learning_rate='auto', max_iter=500, n_jobs=1).fit_transform((x-x.mean(axis=0))/x.std(axis=0))
    if not np.isfinite(y).all(): raise ValueError('Nonfinite embedding')
    return {'embedding':y.tolist(),'note':'Exploratory t-SNE; global distances and cluster sizes are not reliable'}


def distribution_drift(reference, current):
    """Univariate two-sample KS statistic; independent samples assumed."""
    from scipy.stats import ks_2samp
    a,b=_sample(reference),_sample(current)
    if max(len(a),len(b))>10000: raise ValueError('Budget exceeded')
    r=ks_2samp(a,b,method='auto')
    return {'statistic':float(r.statistic),'pvalue':float(r.pvalue),'note':'Independent continuous samples assumed; ties affect p-value calibration'}


def fairness_rates(labels, predictions, groups):
    """Descriptive binary group rates; no causal or legal fairness conclusion."""
    if not all(isinstance(v,(list,tuple)) for v in (labels,predictions,groups)) or not 2<=len(labels)<=10000 or len(labels)!=len(predictions) or len(labels)!=len(groups):
        raise ValueError('Aligned bounded vectors required')
    if any(type(v) is not int or v not in (0,1) for v in [*labels,*predictions]) or any(not isinstance(g,str) or not g or len(g)>128 for g in groups):
        raise ValueError('Binary labels and predictions, nonempty group names required')
    names=sorted(set(groups))
    if not 2<=len(names)<=32: raise ValueError('2–32 groups required')
    out={}
    for g in names:
        ix=[i for i,v in enumerate(groups) if v==g]
        pos=[i for i in ix if labels[i]==1]; neg=[i for i in ix if labels[i]==0]
        out[g]={'n':len(ix),'selection_rate':sum(predictions[i] for i in ix)/len(ix),'tpr':sum(predictions[i] for i in pos)/len(pos) if pos else None,'fpr':sum(predictions[i] for i in neg)/len(neg) if neg else None}
    rates=[r['selection_rate'] for r in out.values()]
    return {'groups':out,'selection_rate_gap':max(rates)-min(rates),'note':'Descriptive group disparities; undefined denominators reported as null; no fairness certification'}
