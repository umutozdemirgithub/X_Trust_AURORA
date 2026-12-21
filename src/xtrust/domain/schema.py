"""Explicit, immutable schema conversion for bounded datasets."""
from enum import Enum
import re
from .dataset import Dataset, Role

class Kind(str, Enum):
    TEXT = 'text'
    INTEGER = 'integer'
    FLOAT = 'float'
    BOOLEAN = 'boolean'

_NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
_INTEGER = re.compile(r'[+-]?[0-9]+\Z')

def convert_schema(dataset: Dataset, kinds: tuple[Kind, ...]) -> Dataset:
    if type(kinds) is not tuple or len(kinds) != len(dataset.columns) or any(type(k) is not Kind for k in kinds):
        raise ValueError('Invalid schema')
    if any(r is Role.ID and k is not Kind.TEXT for r,k in zip(dataset.roles,kinds)):
        raise ValueError('ID must remain text')
    def convert(v, k):
        if v is None: return None
        if k is Kind.TEXT:
            if type(v) is not str: raise ValueError('Text conversion requires original text')
            return v
        if type(v) is not str: raise ValueError('Expected original text')
        if k is Kind.INTEGER and len(v)<=101 and _INTEGER.fullmatch(v): return int(v)
        if k is Kind.FLOAT and len(v)<=128 and _NUMBER.fullmatch(v): return float(v)
        if k is Kind.BOOLEAN and v.lower() in ('true','false'): return v.lower()=='true'
        raise ValueError('Invalid value for declared type')
    rows=[]
    for i,row in enumerate(dataset.rows):
        try: rows.append(tuple(convert(v,k) for v,k in zip(row,kinds)))
        except ValueError as exc: raise ValueError(f'Schema conversion failed at row {i+1}') from exc
    return Dataset(dataset.columns,tuple(rows),dataset.roles)
