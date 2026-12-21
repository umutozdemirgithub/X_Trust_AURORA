"""Pure bounded report payloads; production access remains fail-closed."""
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.distribution import distribution, association
from xtrust.domain.normality import qq_normal, gaussian_kde
from xtrust.domain.artifacts import canonical_json, digest
from xtrust.application.data_hub import summarize
from xtrust.application.execution_policy import ExecutionPolicy, Operation


def preview(dataset: Dataset, column: str, *, bins=10, compare=None):
    summary = summarize(dataset)
    if column not in summary['numeric'] or (compare is not None and compare not in summary['numeric']):
        raise ValueError('Select eligible numeric columns')
    def values(name):
        i = dataset.columns.index(name)
        return tuple(row[i] for row in dataset.rows)
    x = values(column)
    result = {'version': dataset.version_hash, 'column': column,
              'distribution': distribution(x, bins), 'qq': qq_normal(x)}
    if len(x)*128 <= 2_000_000:
        result['kde'] = gaussian_kde(x)
    else:
        result['kde'] = None
    if compare is not None:
        result['association'] = association(x, values(compare))
        result['compare'] = compare
    return result


def report(dataset: Dataset):
    summary = summarize(dataset)
    quality = summary['quality']
    advice = []
    if not quality['rows']:
        advice.append('EMPTY_DATASET')
    if any(quality['missing'].values()):
        advice.append('REVIEW_MISSINGNESS_BEFORE_IMPUTATION')
    if quality['duplicate_rows']:
        advice.append('REVIEW_DUPLICATES_BEFORE_SPLIT')
    if quality['target_copy_candidates']:
        advice.append('REVIEW_POTENTIAL_TARGET_LEAKAGE')
    if Role.TARGET not in dataset.roles:
        advice.append('SELECT_TARGET_IF_SUPERVISED')
    if any(s['iqr_outliers'] for s in summary['numeric'].values()):
        advice.append('REVIEW_IQR_OUTLIERS_NO_AUTOMATIC_REMOVAL')
    payload = {'schema': 1, 'dataset_version': dataset.version_hash,
               'summary': summary, 'advice': advice, 'method': 'descriptive-v1',
               'scope': 'pure-calculation-not-production-qualified'}
    return {'payload': payload, 'sha256': digest(canonical_json(payload))}


class ScientificReports:
    def __init__(self, registry):
        self._registry = registry

    def generate(self, key):
        ExecutionPolicy().authorize(Operation.SCIENTIFIC)
        return report(self._registry.read(key))
