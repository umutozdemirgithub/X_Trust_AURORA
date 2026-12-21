"""Fixed synthetic demonstration only; never reads project or user data."""
from xtrust.domain.dataset import Dataset, Role
from xtrust.application.scientific_report import preview, report


def demo(view):
    data = Dataset(('x', 'y'), ((1, 3), (2, 4), (2, 5), (5, 8), (9, 12), (None, 14)), (Role.FEATURE, Role.TARGET))
    p = preview(data, 'x', bins=5, compare='y')
    d = p['distribution']
    if view == 'Histogram':
        pairs = [(x, y) for i, y in enumerate(d['counts']) for x in (d['edges'][i], d['edges'][i+1])]
    elif view == 'KDE':
        pairs = p['kde']['points']
    elif view == 'ECDF':
        pairs = []
        previous = 0
        for x, y in d['ecdf']:
            pairs.extend(((x, previous), (x, y)))
            previous = y
    elif view == 'Normal Q-Q':
        pairs = p['qq']
    elif view == 'Correlation':
        pairs = [(x, y) for x, y in data.rows if x is not None and y is not None]
    else:
        raise ValueError('Unknown preview view')
    return {'points': [{'x': x, 'y': y} for x, y in pairs], 'provenance': data.version_hash,
            'scope': 'SYNTHETIC DEMO — NOT PROJECT DATA', 'advice': report(data)['payload']['advice']}
