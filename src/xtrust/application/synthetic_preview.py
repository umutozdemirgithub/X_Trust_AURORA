"""Fixed synthetic demonstration only; never reads project or user data."""
from xtrust.domain.dataset import Dataset, Role
from xtrust.application.scientific_report import preview, report


def synthetic_dataset():
    return Dataset(('x', 'y'), ((1, 3), (2, 4), (2, 5), (5, 8), (9, 12), (None, 14)), (Role.FEATURE, Role.TARGET))


def demo(view):
    data = synthetic_dataset()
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


_ADVICE = {
    'REVIEW_MISSINGNESS_BEFORE_IMPUTATION': 'Review missingness before selecting an imputation strategy.',
    'REVIEW_DUPLICATES_BEFORE_SPLIT': 'Review duplicate observations before splitting.',
    'REVIEW_POTENTIAL_TARGET_LEAKAGE': 'Investigate potential target leakage.',
    'SELECT_TARGET_IF_SUPERVISED': 'Select a target for supervised learning.',
    'REVIEW_IQR_OUTLIERS_NO_AUTOMATIC_REMOVAL': 'Review IQR outliers; do not remove automatically.',
    'EMPTY_DATASET': 'No observations available.',
}

def advisor_preview(view):
    result = demo(view)
    return {'scope': result['scope'], 'provenance': result['provenance'],
            'messages': [_ADVICE[code] for code in result['advice']]}


def overview_preview():
    """Fixed demonstration statistics, never a project dataset."""
    data = synthetic_dataset()
    payload = report(data)['payload']
    summary = payload['summary']
    quality = summary['quality']
    return {'scope': 'SYNTHETIC DEMO — NOT PROJECT DATA',
            'provenance': data.version_hash,
            'rows': quality['rows'], 'features': sum(r is Role.FEATURE for r in data.roles),
            'missing': sum(quality['missing'].values()),
            'completeness': quality['completeness'],
            'columns': [{'name': name, 'role': role.value, **summary['numeric'][name]}
                        for name, role in zip(data.columns, data.roles)]}
