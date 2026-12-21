"""Bounded, immutable in-memory dataset contract; no file or worker access."""
from dataclasses import dataclass
from enum import Enum
import math
from .artifacts import canonical_json, digest

class Role(str, Enum):
    FEATURE='feature'
    TARGET='target'
    ID='id'
    GROUP='group'
    TIME='time'
    IGNORE='ignore'
    SENSITIVE='sensitive'

@dataclass(frozen=True)
class Dataset:
    columns: tuple[str, ...]
    rows: tuple[tuple, ...]
    roles: tuple[Role, ...]
    def __post_init__(self):
        if type(self.columns) is not tuple or not 1 <= len(self.columns) <= 256:
            raise ValueError('Invalid columns')
        if any(type(c) is not str or not c.strip() or len(c)>256 for c in self.columns) or len(set(self.columns)) != len(self.columns):
            raise ValueError('Invalid column names')
        if type(self.roles) is not tuple or len(self.roles)!=len(self.columns) or any(type(r) is not Role for r in self.roles):
            raise ValueError('Invalid roles')
        if type(self.rows) is not tuple or len(self.rows)*len(self.columns)>100_000:
            raise ValueError('Dataset exceeds cell budget')
        chars=0
        for row in self.rows:
            if type(row) is not tuple or len(row)!=len(self.columns):
                raise ValueError('Invalid row shape')
            for v in row:
                if type(v) is str:
                    chars+=len(v)
                    if len(v)>4096 or chars>2_000_000:
                        raise ValueError('Text budget exceeded')
                elif v is not None and (type(v) not in (int,float,bool) or abs(v)>1e100 or not math.isfinite(v)):
                    raise ValueError('Invalid cell')
    @property
    def data_hash(self):
        return digest(canonical_json([self.columns,self.rows]))
    @property
    def version_hash(self):
        return digest(canonical_json([self.data_hash,[r.value for r in self.roles]]))
    def quality(self):
        n=len(self.rows)
        missing={c:sum(row[i] is None for row in self.rows) for i,c in enumerate(self.columns)}
        duplicates=n-len({canonical_json(row) for row in self.rows})
        targets=[i for i,r in enumerate(self.roles) if r is Role.TARGET]
        copies=[]
        for i,r in enumerate(self.roles):
            if r is Role.FEATURE:
                for j in targets:
                    if n and any(row[j] is not None for row in self.rows) and all(canonical_json(row[i])==canonical_json(row[j]) for row in self.rows):
                        copies.append((self.columns[i],self.columns[j]))
        return dict(rows=n,missing=missing,duplicate_rows=duplicates,target_copy_candidates=copies,
                    completeness=1-sum(missing.values())/(n*len(self.columns)) if n else None)
