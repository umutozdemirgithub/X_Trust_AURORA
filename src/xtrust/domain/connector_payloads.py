"""Bounded input adapters for materialized payloads; no network clients or credentials."""
import json
import sqlite3
from contextlib import closing
from .dataset import Dataset,Role
from .artifacts import digest

def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError('Duplicate JSON key')
        d[k]=v
    return d

def checked_object(payload,*,expected_sha256):
    if type(payload) is not bytes or not 0<len(payload)<=8_000_000 or digest(payload)!=expected_sha256:
        raise ValueError('Object byte limit or checksum mismatch')
    return payload

def decode_jsonl(payload,columns):
    if type(payload) is not bytes or not 0<len(payload)<=8_000_000 or type(columns) is not tuple or not 1<=len(columns)<=256 or len(set(columns))!=len(columns):
        raise ValueError('Invalid bounded JSONL request')
    rows=[]
    for line in payload.decode('utf-8-sig').splitlines():
        if not line.strip(): continue
        if len(line)>131072 or (len(rows)+1)*len(columns)>100000: raise ValueError('JSONL row/cell limit')
        row=json.loads(line,object_pairs_hook=_unique)
        if type(row) is not dict or set(row)!=set(columns): raise ValueError('JSONL schema mismatch')
        rows.append(tuple(row[c] for c in columns))
    if not rows: raise ValueError('Empty event batch')
    return Dataset(columns,tuple(rows),(Role.IGNORE,)*len(columns))

def decode_sqlite(payload,table):
    """Materialized SQLite database, one named ordinary table, no arbitrary SQL."""
    if type(payload) is not bytes or not 100<=len(payload)<=8_000_000 or not payload.startswith(b'SQLite format 3\0'):
        raise ValueError('Invalid database bytes')
    if type(table) is not str or not 1<=len(table)<=128 or '\0' in table or table.startswith('sqlite_'):
        raise ValueError('Invalid table name')
    with closing(sqlite3.connect(':memory:')) as db:
        if not hasattr(db,'deserialize'): raise RuntimeError('SQLite deserialize unavailable')
        db.deserialize(payload)
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA query_only=ON')
        items=db.execute('SELECT name,type,ncol FROM pragma_table_list WHERE schema=? AND name=?',('main',table)).fetchall()
        if len(items)!=1 or items[0][1]!='table' or not 1<=items[0][2]<=256:
            raise ValueError('Only bounded ordinary tables permitted')
        n=items[0][2]
        # Quote user table as an identifier. The SQL grammar is fixed.
        name='"'+table.replace('"','""')+'"'
        cur=db.execute('SELECT * FROM '+name+' LIMIT ?', (100000//n+1,))
        columns=tuple(c[0] for c in cur.description)
        rows=tuple(tuple(row) for row in cur)
        if not rows or len(rows)*len(columns)>100000: raise ValueError('Database row/cell limit')
    return Dataset(columns,rows,(Role.IGNORE,)*len(columns))
