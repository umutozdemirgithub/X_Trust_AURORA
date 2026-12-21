"""Explicit, immutable schema conversion for bounded datasets."""
from enum import Enum
import re
from datetime import datetime, date
from .dataset import Dataset, Role

class Kind(str, Enum):
    TEXT = 'text'
    INTEGER = 'integer'
    FLOAT = 'float'
    BOOLEAN = 'boolean'
    DATETIME = 'datetime'
    CATEGORY = 'category'

_NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z')
_INTEGER = re.compile(r'[+-]?[0-9]+\Z')

def convert_schema(dataset: Dataset, kinds: tuple[Kind, ...]) -> Dataset:
    if type(kinds) is not tuple or len(kinds) != len(dataset.columns) or any(type(k) is not Kind for k in kinds):
        raise ValueError('Invalid schema')
    if any(r is Role.ID and k is not Kind.TEXT for r,k in zip(dataset.roles,kinds)):
        raise ValueError('ID must remain text')
    def convert(v, k):
        if v is None: return None
        if k in (Kind.TEXT, Kind.CATEGORY):
            if type(v) is not str: raise ValueError('Text conversion requires original text')
            return v
        if type(v) is not str: raise ValueError('Expected original text')
        if k is Kind.DATETIME:
            # Preserve timezone offset and reject ambiguous locale formats.
            if re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', v):
                return date.fromisoformat(v).isoformat()
            if re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})?', v):
                return datetime.fromisoformat(v.replace('Z', '+00:00')).isoformat()
            raise ValueError('Expected ISO datetime')
        if k is Kind.INTEGER and len(v)<=101 and _INTEGER.fullmatch(v): return int(v)
        if k is Kind.FLOAT and len(v)<=128 and _NUMBER.fullmatch(v): return float(v)
        if k is Kind.BOOLEAN and v.lower() in ('true','false'): return v.lower()=='true'
        raise ValueError('Invalid value for declared type')
    rows=[]
    for i,row in enumerate(dataset.rows):
        try: rows.append(tuple(convert(v,k) for v,k in zip(row,kinds)))
        except ValueError as exc: raise ValueError(f'Schema conversion failed at row {i+1}') from exc
    return Dataset(dataset.columns,tuple(rows),dataset.roles)


def suggest_schema(dataset: Dataset) -> tuple[Kind, ...]:
    """Conservative suggestions only; never mutate or automatically convert data."""
    result = []
    for i, role in enumerate(dataset.roles):
        values = [row[i] for row in dataset.rows if row[i] is not None]
        if role is Role.ID or not values or any(type(v) is not str for v in values):
            result.append(Kind.TEXT)
            continue
        if any(re.match(r'[+-]?0[0-9]', v) for v in values):
            result.append(Kind.TEXT)
            continue
        column = Dataset((dataset.columns[i],), tuple((v,) for v in values), (role,))
        for kind in (Kind.BOOLEAN, Kind.INTEGER, Kind.FLOAT, Kind.DATETIME):
            try:
                convert_schema(column, (kind,))
            except ValueError:
                continue
            result.append(kind)
            break
        else:
            result.append(Kind.TEXT)
    return tuple(result)


def validate_typed_schema(dataset: Dataset, kinds: tuple[Kind,...]) -> None:
    """Verify actual typed cells, not merely a declaration hash."""
    if type(dataset) is not Dataset or type(kinds) is not tuple or len(kinds)!=len(dataset.columns) or any(type(k) is not Kind for k in kinds):
        raise ValueError('Invalid typed schema')
    for i,(kind,role) in enumerate(zip(kinds,dataset.roles)):
        if role is Role.ID and kind is not Kind.TEXT: raise ValueError('ID must remain text')
        for row in dataset.rows:
            value=row[i]
            if value is None: continue
            expected={Kind.TEXT:(str,),Kind.CATEGORY:(str,),Kind.INTEGER:(int,),Kind.FLOAT:(int,float),Kind.BOOLEAN:(bool,),Kind.DATETIME:(str,)}[kind]
            if type(value) not in expected: raise ValueError('Declared kind does not match typed cell')
            if kind is Kind.DATETIME:
                # Match the same ISO-only validator used by the conversion operation.
                if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}(T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})?)?',value):
                    raise ValueError('Invalid ISO datetime')
                datetime.fromisoformat(value.replace('Z','+00:00'))
