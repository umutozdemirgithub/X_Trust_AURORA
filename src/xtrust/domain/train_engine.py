"""Parameterized, bounded train-only scientific engine, not an OS boundary.

No demo fixtures, external IO or gate issuance. Explicit methods, exact role binding,
complete-case policy and provenance. Production callers must use the guarded facade.
"""
import math
from collections import Counter
from .artifacts import canonical_json, digest
from .dataset import Dataset, Role
from .dataset_contract import bind_contract, require_train_only
from . import closure_quality as quality, closure_expanded as expanded
from . import closure_science as science, closure_multivariate as multi
from . import advanced_science as advanced, extended_science as ext
from .closure_diagnostics import zero_mass, format_audit, range_audit, separability
from .consolidated_science import histogram_mi, trend
from .scientific_inference import bootstrap_mean, mean_interval
from .descriptive import describe
from .science_expansion import fuzzy_duplicates, label_conflicts, embedding_shift

from .engine_inventory import METHODS, ALL_METHODS

def _json_safe(value):
    import numpy as np
    if isinstance(value,np.ndarray): return _json_safe(value.tolist())
    if isinstance(value,np.generic): return _json_safe(value.item())
    if isinstance(value,dict): return {str(k):_json_safe(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [_json_safe(v) for v in value]
    if isinstance(value,float) and not math.isfinite(value): return None
    return value

def analyze(data, kinds, plan, *, method, columns, options=None):
    contract=bind_contract(data,kinds)
    rows=require_train_only(data, plan, contract, plan.train)
    # Identical rows in different partitions are a conservative leakage blocker.
    partition_keys=[{digest(canonical_json(data.rows[i])) for i in part} for part in (plan.train,plan.validation,plan.test)]
    if partition_keys[0]&partition_keys[1] or partition_keys[0]&partition_keys[2] or partition_keys[1]&partition_keys[2]:
        raise PermissionError('Duplicate observations cross split boundaries')
    return _analyze_rows(data,kinds,rows,method=method,columns=columns,options=options,
                         dataset_hash=data.version_hash,contract_hash=contract.contract_hash,
                         split_hash=plan.split_hash,split_method=plan.method,
                         ordered_train=tuple(sorted(plan.train))==plan.train)


def _analyze_rows(data,kinds,rows,*,method,columns,options,dataset_hash,contract_hash,
                  split_hash,split_method,ordered_train):
    """Kernel entry: rows must come from a verified split or a verified capsule."""
    if method not in ALL_METHODS: raise ValueError('Unsupported method')
    options={} if options is None else options
    if type(options) is not dict: raise ValueError('Options must be a mapping')
    limits={'bootstrap_mean':{'resamples','seed','confidence','method'},'mean_interval':{'confidence'},'kde':{'points'},'lof':{'neighbors'},'histogram_mi':{'bins'},
            'pca':{'components'},'tsne':{'perplexity'},'silhouette':{'k'},'seasonality':{'period'},
            'acf':{'lags'},'welch':{'fs','segment'},'range_audit':{'lower','upper'},'fuzzy_duplicates':{'threshold'}}
    if set(options)-limits.get(method,set()): raise ValueError('Unexpected method options')
    contract=bind_contract(data,kinds)
    if type(columns) not in (tuple,list) or not columns or len(columns)!=len(set(columns)):
        raise ValueError('Unique selected columns required')
    eligible=set(contract.features+contract.targets+contract.time_columns)
    if not set(columns)<=eligible: raise PermissionError('Excluded or unknown column')
    indices=[data.columns.index(c) for c in columns]
    if method=='class_balance' and (len(columns)!=1 or columns[0] not in contract.targets):
        raise ValueError('Select a target')
    if method in ('feature_target','separability','label_conflicts') and (columns[-1] not in contract.targets or not set(columns[:-1])<=set(contract.features)):
        raise ValueError('Select features followed by target')
    if method=='temporal_gaps' and (len(columns)!=1 or columns[0] not in contract.time_columns):
        raise ValueError('Select a time column')
    if method in ('isolation_forest','lof','pca','tsne','silhouette','vif','embedding_shift') and not set(columns)<=set(contract.features):
        raise PermissionError('Unsupervised methods require feature-only selection')
    if method=='bootstrap_mean' and (type(options.get('resamples',2000)) is not int or len(rows)*options.get('resamples',2000)>5_000_000):
        raise ValueError('Bootstrap operation budget exceeded')
    selected=[tuple(r[i] for i in indices) for r in rows]
    records=[dict(zip(columns,r)) for r in selected]
    clean=[r for r in selected if all(v is not None for v in r)]
    numeric=lambda: _numeric(clean)
    def series():
        if len(columns)!=1: raise ValueError('Single column required')
        return [r[0] for r in numeric()]
    def summary():
        import numpy as np
        x=series()
        result=quality.robust_summary(x)
        counts, edges=np.histogram(x,bins=min(32,max(5,int(len(x)**.5))))
        result["histogram"]={"edges":edges.tolist(),"counts":counts.tolist()}
        q1, median, q3 = np.quantile(x, [.25,.5,.75])
        iqr = q3-q1
        inside = [v for v in x if q1-1.5*iqr <= v <= q3+1.5*iqr]
        result["boxplot"] = dict(q1=float(q1), median=float(median), q3=float(q3),
                                 low=float(min(inside)), high=float(max(inside)),
                                 outlier_count=len(x)-len(inside))
        # Bounded density grid; constant or oversized inputs retain histogram/box.
        if len(x)*128 <= 2_000_000 and min(x) != max(x):
            from .normality import gaussian_kde
            try:
                result["density"] = gaussian_kde(x, points=128)
            except ValueError:
                pass
        return result
    def iqr_summary():
        import numpy as np
        x = series()
        result = describe(x)
        result['count'] = result.pop('iqr_outliers')
        result['observations'] = len(x)
        result['missing'] = len(selected)-len(x)
        if not x:
            return result
        q1, q3 = result['q1'], result['q3']
        spread = q3-q1
        lo, hi = q1-1.5*spread, q3+1.5*spread
        inside = [v for v in x if lo <= v <= hi]
        result.update(iqr=spread, lower_fence=lo, upper_fence=hi,
                      outlier_fraction=result['count']/len(x))
        counts, edges = np.histogram(x, bins=min(32,max(5,int(len(x)**.5))))
        result['histogram'] = dict(edges=edges.tolist(), counts=counts.tolist())
        result['boxplot'] = dict(q1=q1, median=result['median'], q3=q3,
                                 low=min(inside), high=max(inside), outlier_count=result['count'])
        return result
    def q():
        return Dataset(tuple(columns),tuple(selected),tuple(data.roles[i] for i in indices)).quality()
    def profile():
        return quality.profile(records)
    def recommendations():
        info=q(); hints=[]
        if any(info['missing'].values()): hints.append('Review missingness before train-fitted imputation.')
        if info['duplicate_rows']: hints.append('Review duplicates and entity grouping before modeling.')
        if info['target_copy_candidates']: hints.append('Investigate target-copy leakage; do not automatically drop.')
        return hints
    def text():
        if len(columns)!=1 or any(type(r[0]) is not str for r in clean): raise ValueError('Select a text field')
        return expanded.text_profile([r[0] for r in clean])
    def class_counts():
        counts=Counter(canonical_json(r[0]).decode() for r in clean)
        if not counts: raise ValueError('No observed classes')
        return {'counts':dict(counts),'ratio':max(counts.values())/min(counts.values())}
    def separation():
        if not clean or any(type(v) not in (int,float) for r in clean for v in r[:-1]):
            raise ValueError('Numeric features and observed class required')
        return separability([r[:-1] for r in clean],[canonical_json(r[-1]).decode() for r in clean])
    def drift():
        x=series()
        if len(x)<6: raise ValueError('Two windows of at least three observations required')
        return science.distribution_drift(x[:len(x)//2],x[len(x)//2:])
    def format_check():
        if len(columns)!=1: raise ValueError('One text field required')
        return format_audit([r[0] for r in clean])
    def fuzzy():
        if len(columns)!=1: raise ValueError('One text column required')
        return fuzzy_duplicates([r[0] for r in clean],**options)
    def anderson_normal():
        from scipy.stats import anderson
        x=series()
        if not 8<=len(x)<=10000 or min(x)==max(x): raise ValueError('Anderson-Darling requires 8-10000 nonconstant observations')
        result=anderson(x,dist='norm')
        return {'statistic':float(result.statistic),'critical_values':result.critical_values.tolist(),
                'significance_percent':result.significance_level.tolist(),
                'note':'Normal distribution with fitted location/scale; independent observations assumed.'}
    from .normality import gaussian_kde, qq_normal
    calls={
        'profile':profile,'types':lambda:{c:info['types'] for c,info in profile()['columns'].items()},
        'cardinality':lambda:profile()['columns'],'constant':lambda: {c:{'dominant_fraction':max(Counter(canonical_json(r[j]) for r in selected if r[j] is not None).values(),default=0)/max(1,sum(r[j] is not None for r in selected))} for j,c in enumerate(columns)},
        'missingness':lambda:{'missing_counts':q()['missing'],'complete_rows':len(clean)},
        'duplicates':lambda:{'exact_duplicates':q()['duplicate_rows']},
        'fuzzy_duplicates':fuzzy,'label_conflicts':lambda:label_conflicts(clean),
        'embedding_shift':lambda:embedding_shift(numeric()),
        'summary':summary,'mean_interval':lambda:mean_interval(series(),**options),'kde':lambda:gaussian_kde(series(),**options),'normal_qq':lambda:qq_normal(series()),'anderson_normal':anderson_normal,'bootstrap_mean':lambda:bootstrap_mean(series(),**options),
        'format_audit':format_check,'range_audit':lambda:range_audit(series(),**options),'separability':separation,'train_window_drift':drift,
        'shape':lambda:expanded.shape(series()),'shapiro':lambda:quality.normality(series()),
        'zero_mass':lambda:zero_mass(series()),'iqr_outliers':iqr_summary,
        'isolation_forest':lambda:science.anomaly_detection(numeric()),'lof':lambda:science.anomaly_detection(numeric(),'lof',**options),
        'pearson':lambda:advanced.correlation(numeric(),'pearson'),'spearman':lambda:advanced.correlation(numeric(),'spearman'),
        'kendall':lambda:advanced.correlation(numeric(),'kendall'),'histogram_mi':lambda:histogram_mi(numeric(),**options),
        'vif':lambda:ext.vif(numeric()),'feature_target':lambda:multi.feature_target(numeric()),
        'pca':lambda:advanced.pca(numeric(),**options),'tsne':lambda:science.latent_tsne(numeric(),**options),
        'silhouette':lambda:multi.cluster_tendency(numeric(),**options),'seasonality':lambda:science.seasonality(series(),**options),
        'trend':lambda:trend(series()),'stationarity_screen':lambda:multi.stationarity_screen(series()),
        'acf':lambda:ext.autocorrelation(series(),**options),'welch':lambda:advanced.spectrum(series(),options.get('fs',1),segment=options.get('segment',32)),
        'temporal_gaps':lambda:expanded.temporal_gaps(series()),'class_balance':class_counts,
        'target_copy':lambda:q()['target_copy_candidates'],'text_profile':text,
        'hypotheses':recommendations,'blueprint':recommendations,
        'reproducibility':lambda:{'dataset':dataset_hash,'contract':contract_hash,'split':split_hash},
        'report_payload':lambda:{'profile':profile(),'quality':q(),'recommendations':recommendations()},
    }
    temporal={'seasonality','trend','stationarity_screen','acf','welch','temporal_gaps','train_window_drift','embedding_shift'}
    if method in temporal and (split_method not in ('temporal','rolling') or len(clean)!=len(selected) or not ordered_train):
        raise ValueError('Time-series methods need chronological split and no missing observations')
    if method in temporal:
        if len(contract.time_columns)!=1: raise ValueError('Exactly one time role required')
        t=[r[data.columns.index(contract.time_columns[0])] for r in rows]
        if any(type(v) not in (int,float) for v in t) or any(b<=a for a,b in zip(t,t[1:])):
            raise ValueError('Strictly increasing numeric timestamps required')
        if method not in ('temporal_gaps','train_window_drift','embedding_shift') and len(t)>2:
            step=t[1]-t[0]
            if any(not math.isclose(b-a,step,rel_tol=1e-8,abs_tol=0) for a,b in zip(t,t[1:])):
                raise ValueError('Uniform sampling required')
    result=_json_safe(calls[method]())
    payload={'version':1,'scope':'TRAIN_ONLY_INTERNAL','method':method,'columns':list(columns),
             'options':options,'dataset_hash':dataset_hash,'contract_hash':contract_hash,
             'split_hash':split_hash,'train_rows':len(rows),'complete_cases':len(clean),
             'limitations':'Exploratory results; complete-case numeric analysis, no automatic gate or causal conclusion.',
             'result':result}
    return {'payload':payload,'sha256':digest(canonical_json(payload))}

def _numeric(rows):
    if not rows or any(type(v) not in (int,float) for r in rows for v in r):
        raise ValueError('Complete finite numeric observations required')
    return rows
