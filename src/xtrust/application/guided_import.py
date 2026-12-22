"""Bounded CSV selection and explicit sealed import request construction."""
from pathlib import Path
from xtrust.infrastructure.sandbox_launcher import _bounded_read
from xtrust.domain.csv_contract import decode_csv
from xtrust.domain.schema import suggest_schema
from xtrust.domain.artifacts import digest


def decode_selected(raw, path, delimiter=',', sheet='Sheet1'):
    from xtrust.domain.dataset import Dataset
    suffix = Path(path).suffix.lower()
    if suffix == '.csv':
        return decode_csv(raw, delimiter=delimiter)
    if suffix == '.xlsx':
        from xtrust.infrastructure.xlsx_contract import decode_xlsx
        data = decode_xlsx(raw, sheet=sheet)
    elif suffix == '.parquet':
        from xtrust.infrastructure.parquet_contract import decode_parquet
        data = decode_parquet(raw)
    else:
        raise ValueError('Unsupported dataset format')
    def text(v):
        if v is None or v == '': return None
        if type(v) is bool: return str(v).lower()
        return str(v)
    return Dataset(data.columns, tuple(tuple(text(v) for v in row) for row in data.rows), data.roles)


def inspect_csv(path, delimiter=',', sheet='Sheet1'):
    raw = _bounded_read(Path(path), 4_000_000)
    data = decode_selected(raw, path, delimiter, sheet)
    return {'columns': list(data.columns), 'kinds': [k.value for k in suggest_schema(data)],
            'column_missing': [sum(row[i] is None for row in data.rows) for i in range(len(data.columns))],
            'rows': len(data.rows), 'missing': sum(v is None for row in data.rows for v in row), 'sha256': digest(raw)}


def import_parameters(path, sha256, roles, kinds, validation_key, test_key, delimiter=',', *, method='random', validation=.2, test=.2, seed=42, sheet='Sheet1'):
    if method not in ('random', 'stratified', 'group', 'temporal'):
        raise ValueError('Unsupported split method')
    if not (0 < validation < 1 and 0 < test < 1 and validation + test < 1):
        raise ValueError('Invalid split fractions')
    if roles.count('target') != 1 or 'feature' not in roles:
        raise ValueError('Select one target and at least one feature')
    return {'path': path, 'sha256': sha256, 'roles': roles, 'kinds': kinds,
            'method': method, 'validation': validation, 'test': test, 'seed': seed, 'delimiter': delimiter, 'sheet': sheet,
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
            'scope': 'TRAIN_ONLY',
            'missing': sum(v is None for row in data.rows for v in row),
            'features': sum(getattr(r, 'value', r) == 'feature' for r in data.roles)}


def create_local_custodian_keys(directory):
    """Create separate local research keys, never overwrite existing files."""
    import tempfile
    import shutil
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization as s
    from xtrust.infrastructure.sandbox_launcher import _plain
    parent = Path(directory)
    _plain(parent, True)
    root = Path(tempfile.mkdtemp(prefix='xtrust-custodian-', dir=parent))
    try:
        result = {}
        for role in ('validation', 'test'):
            key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
            for kind, payload in (
                ('private', key.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption())),
                ('public', key.public_key().public_bytes(s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo)),
            ):
                path = root / f'{role}_{kind}.pem'
                import os
                with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as stream:
                    stream.write(payload)
                if kind == 'public':
                    result[role] = str(path)
        return {**result, 'directory': str(root)}
    except Exception:
        shutil.rmtree(root)
        raise
