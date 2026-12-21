"""Bounded CSV selection and explicit sealed import request construction."""
from pathlib import Path
from xtrust.infrastructure.sandbox_launcher import _bounded_read
from xtrust.domain.csv_contract import decode_csv
from xtrust.domain.schema import suggest_schema
from xtrust.domain.artifacts import digest


def inspect_csv(path, delimiter=','):
    raw = _bounded_read(Path(path), 4_000_000)
    data = decode_csv(raw, delimiter=delimiter)
    return {'columns': list(data.columns), 'kinds': [k.value for k in suggest_schema(data)],
            'column_missing': [sum(row[i] is None for row in data.rows) for i in range(len(data.columns))],
            'rows': len(data.rows), 'missing': sum(v is None for row in data.rows for v in row), 'sha256': digest(raw)}


def import_parameters(path, sha256, roles, kinds, validation_key, test_key, delimiter=',', *, method='random', validation=.2, test=.2, seed=42):
    if method not in ('random', 'stratified', 'group', 'temporal'):
        raise ValueError('Unsupported split method')
    if not (0 < validation < 1 and 0 < test < 1 and validation + test < 1):
        raise ValueError('Invalid split fractions')
    if roles.count('target') != 1 or 'feature' not in roles:
        raise ValueError('Select one target and at least one feature')
    return {'path': path, 'sha256': sha256, 'roles': roles, 'kinds': kinds,
            'method': method, 'validation': validation, 'test': test, 'seed': seed, 'delimiter': delimiter,
            'validation_public_pem': _bounded_read(Path(validation_key), 16384).decode('ascii'),
            'test_public_pem': _bounded_read(Path(test_key), 16384).decode('ascii')}


def train_preview(raw, expected):
    """Bounded display of the verified training projection only."""
    from xtrust.domain.train_capsule import decode_capsule
    data, _, _ = decode_capsule(raw, expected)
    width = min(12, len(data.columns))
    def display(value):
        return "—" if value is None else str(value)[:160]
    return {'columns': list(data.columns[:width]),
            'rows': [[display(v) for v in row[:width]] for row in data.rows[:20]],
            'total_rows': len(data.rows), 'total_columns': len(data.columns),
            'scope': 'TRAIN_ONLY'}
