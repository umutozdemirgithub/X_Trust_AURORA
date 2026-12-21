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
            'rows': len(data.rows), 'sha256': digest(raw)}


def import_parameters(path, sha256, roles, kinds, validation_key, test_key, delimiter=','):
    return {'path': path, 'sha256': sha256, 'roles': roles, 'kinds': kinds,
            'method': 'random', 'delimiter': delimiter,
            'validation_public_pem': _bounded_read(Path(validation_key), 16384).decode('ascii'),
            'test_public_pem': _bounded_read(Path(test_key), 16384).decode('ascii')}
