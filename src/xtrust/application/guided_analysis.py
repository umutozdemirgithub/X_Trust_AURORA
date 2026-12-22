"""Typed form metadata for sealed analysis; engine remains authoritative."""
import math
from xtrust.domain.engine_inventory import ALL_METHODS

OPTIONS = {
    'range_audit': [('lower', 'float', ''), ('upper', 'float', '')],
    'seasonality': [('period', 'int', '')],
    'bootstrap_mean': [('resamples','int','2000'),('seed','int','42'),('confidence','float','0.95')],
    'mean_interval': [('confidence','float','0.95')], 'kde': [('points','int','128')],
    'lof': [('neighbors','int','5')], 'histogram_mi': [('bins','int','10')],
    'pca': [('components','int','2')], 'tsne': [('perplexity','float','5')],
    'silhouette': [('k','int','2')], 'acf': [('lags','int','10')],
    'welch': [('fs','float','1'),('segment','int','32')], 'fuzzy_duplicates': [('threshold','float','0.8')],
}

LABELS = {
    'lower': 'Lower bound', 'upper': 'Upper bound', 'period': 'Season length (samples)',
    'resamples': 'Bootstrap repetitions', 'seed': 'Random seed', 'confidence': 'Confidence level (0–1)',
    'points': 'Density grid points', 'neighbors': 'Nearest neighbors', 'bins': 'Histogram bins',
    'components': 'Principal components', 'perplexity': 't-SNE perplexity', 'k': 'Number of clusters',
    'lags': 'Maximum lag (samples)', 'fs': 'Sampling frequency (Hz)', 'segment': 'Segment length (samples)',
    'threshold': 'Similarity threshold (0–1)',
}

def fields(action):
    method = action.removeprefix('sealed_')
    if not action.startswith('sealed_') or method not in ALL_METHODS:
        return []
    return [dict(name=n, kind=k, default=v, label=LABELS[n]) for n,k,v in OPTIONS.get(method, [])]

def parameters(action, vault, columns, values):
    if not action.startswith('sealed_') or action[7:] not in ALL_METHODS:
        raise ValueError('Unknown analysis')
    if not isinstance(columns,list) or not columns or any(not isinstance(c,str) or not c for c in columns) or len(set(columns)) != len(columns):
        raise ValueError('Select unique columns')
    specs = {f['name']:f for f in fields(action)}
    if not isinstance(values,dict) or set(values)-set(specs):
        raise ValueError('Unknown options')
    options = {}
    for name,spec in specs.items():
        value = values.get(name,spec['default'])
        if not isinstance(value,str) or not value.strip():
            raise ValueError('Enter '+name)
        number = int(value) if spec['kind']=='int' else float(value)
        if not math.isfinite(number): raise ValueError('Finite option required')
        options[name]=number
    return dict(vault=vault,columns=columns,options=options)

_SINGLE_NUMERIC = frozenset('summary bootstrap_mean mean_interval shape shapiro anderson_normal normal_qq zero_mass kde iqr_outliers range_audit train_window_drift seasonality trend stationarity_screen acf welch'.split())
_TEXT = frozenset(('format_audit','fuzzy_duplicates','text_profile'))
_MATRIX = frozenset('isolation_forest lof embedding_shift pearson spearman kendall histogram_mi vif pca tsne silhouette'.split())
_TARGET_LAST = frozenset(('feature_target','separability','label_conflicts'))


def suggest_columns(action, schema):
    """Conservative schema-based defaults, never scientific eligibility approval."""
    method=action.removeprefix('sealed_')
    if method not in ALL_METHODS:
        return {'columns':[],'note':'Select an analysis.'}
    features=[r['name'] for r in schema if r['role']=='feature']
    numeric=[r['name'] for r in schema if r['role']=='feature' and r['kind'] in ('integer','float')]
    text=[r['name'] for r in schema if r['role']=='feature' and r['kind'] in ('text','category')]
    target=[r['name'] for r in schema if r['role']=='target']
    time=[r['name'] for r in schema if r['role']=='time' and r['kind'] in ('integer','float')]
    numeric_target=[r['name'] for r in schema if r['role']=='target' and r['kind'] in ('integer','float')]
    if method in _SINGLE_NUMERIC:
        cols=numeric[:1]; note='Select one numeric feature.'
    elif method in _TEXT:
        cols=text[:1]; note='Select one text/category column.'
    elif method in _MATRIX:
        cols=numeric[:2] if len(numeric)>=2 else []; note='Select numeric features (two recommended).'
    elif method=='temporal_gaps':
        cols=time[:1]; note='Select the numeric time column.'
    elif method=='class_balance':
        cols=target[:1]; note='Select the target.'
    elif method in _TARGET_LAST:
        required=numeric_target if method=='feature_target' else target
        predictors=features[:2] if method=='label_conflicts' else numeric[:2]
        cols=predictors+required[:1] if predictors and required else []
        note='Select features and target; target automatically placed last.'
    elif method=='target_copy':
        cols=features+target; note='Compare features and target.'
    else:
        cols=features; note='Select features.'
    if not cols: note='No suitable default columns for this method. Check roles/types or choose another method.'
    return {'columns':cols,'note':note,'single':method in _SINGLE_NUMERIC or method in _TEXT or method in ('temporal_gaps','class_balance')}


def order_columns(action, columns, schema):
    method=action.removeprefix('sealed_')
    if method in _TARGET_LAST:
        targets={r['name'] for r in schema if r['role']=='target'}
        return [c for c in columns if c not in targets]+[c for c in columns if c in targets]
    return list(columns)

def check_column_selection(action, columns, schema, split_method=None):
    """Cheap form/role/type preflight; kernel still checks scientific assumptions."""
    method=action.removeprefix('sealed_')
    by_name={r['name']:r for r in schema}
    if not columns or any(c not in by_name for c in columns):
        raise ValueError('Select eligible training columns')
    selected=[by_name[c] for c in columns]
    numeric=lambda r:r['kind'] in ('integer','float')
    if method in _SINGLE_NUMERIC and (len(selected)!=1 or not numeric(selected[0])):
        raise ValueError('One numeric column required')
    if method in _TEXT and (len(selected)!=1 or selected[0]['kind'] not in ('text','category')):
        raise ValueError('One text or category column required')
    if method in _MATRIX and (len(selected)<2 or any(not numeric(r) or r['role']!='feature' for r in selected)):
        raise ValueError('Select at least two numeric features for batch settings')
    if method in _TARGET_LAST:
        if len(selected)<2 or selected[-1]['role']!='target' or any(r['role']!='feature' for r in selected[:-1]):
            raise ValueError('Select feature(s) and target')
        if method in ('feature_target','separability') and any(not numeric(r) for r in (selected if method=='feature_target' else selected[:-1])):
            raise ValueError('Numeric columns required')
    if method=='class_balance' and (len(selected)!=1 or selected[0]['role']!='target'):
        raise ValueError('Select only the target')
    if method=='temporal_gaps' and (len(selected)!=1 or selected[0]['role']!='time' or not numeric(selected[0])):
        raise ValueError('Select numeric time column')
    if method in ('seasonality','trend','stationarity_screen','acf','welch','temporal_gaps','train_window_drift','embedding_shift') and split_method not in ('temporal','rolling'):
        raise ValueError('Chronological split required')
