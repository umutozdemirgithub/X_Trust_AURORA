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
