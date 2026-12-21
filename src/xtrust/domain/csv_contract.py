"""Pure bounded CSV decoder. No filesystem access or scientific gate bypass.
All nonempty fields remain text to preserve identifiers and leading zeros.
"""
import csv
import io
from .dataset import Dataset, Role


def decode_csv(payload: bytes, *, delimiter: str = ',') -> Dataset:
    if type(payload) is not bytes or not 0 < len(payload) <= 4_000_000:
        raise ValueError('Invalid CSV byte budget')
    if delimiter not in (',', ';', '\t'):
        raise ValueError('Unsupported delimiter')
    try:
        text = payload.decode('utf-8-sig', errors='strict')
        if '\x00' in text:
            raise ValueError('NUL in CSV')
        reader = csv.reader(io.StringIO(text, newline=''), delimiter=delimiter, strict=True)
        columns = tuple(next(reader, ()))
        roles = (Role.IGNORE,) * len(columns)
        Dataset(columns, (), roles)
        rows = []
        chars = 0
        for row in reader:
            if len(row) != len(columns) or (len(rows)+1)*len(columns)>100_000:
                raise ValueError('CSV shape or cell budget exceeded')
            chars += sum(map(len,row))
            if chars > 2_000_000 or any(len(v)>4096 for v in row):
                raise ValueError('CSV text budget exceeded')
            rows.append(tuple(v if v != '' else None for v in row))
        return Dataset(columns, tuple(rows), roles)
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Invalid CSV encoding or syntax') from exc
