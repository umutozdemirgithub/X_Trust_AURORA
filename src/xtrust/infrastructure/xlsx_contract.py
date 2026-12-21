"""Bounded XLSX decoder for isolated test inputs; not a scientific gate bypass."""
import io
import datetime
import zipfile
from ..domain.dataset import Dataset, Role
from .archive_guard import inspect_zip


def decode_xlsx(payload: bytes, *, sheet: str) -> Dataset:
    if type(payload) is not bytes or not 0 < len(payload) <= 4_000_000:
        raise ValueError('Invalid XLSX byte budget')
    if type(sheet) is not str or not sheet:
        raise ValueError('Explicit worksheet required')
    try:
        inspect_zip(io.BytesIO(payload), max_entries=512, max_bytes=16_000_000,
                    max_archive_bytes=4_000_000, verify_payload=True)
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            for name in z.namelist():
                if name.lower().endswith(('.xml', '.rels')):
                    raw=z.read(name)
                    if b'\x00' in raw or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
                        raise ValueError('Unsupported XML declaration')
                if any(x in name.lower() for x in ('vbaproject','externallinks/','embeddings/','activex/')):
                    raise ValueError('Unsupported active or external content')
    except (zipfile.BadZipFile, RuntimeError) as exc:
        raise ValueError('Invalid XLSX archive') from exc
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError('XLSX backend unavailable') from exc
    book=load_workbook(io.BytesIO(payload), read_only=True, data_only=False, keep_links=False)
    try:
        if sheet not in book.sheetnames:
            raise ValueError('Unknown worksheet')
        ws=book[sheet]
        if ws.max_column is None or ws.max_row is None or not 1 <= ws.max_column <= 256 or ws.max_row*ws.max_column > 100_256:
            raise ValueError('Worksheet dimensions exceed budget')
        it=ws.iter_rows()
        columns=tuple(c.value for c in next(it, ()))
        roles=(Role.IGNORE,)*len(columns)
        Dataset(columns, (), roles)
        rows=[]
        chars=0
        for row in it:
            vals=[]
            for c in row:
                if c.data_type in ('f','e'):
                    raise ValueError('Formula or error cell unsupported')
                v=c.value
                if isinstance(v,(datetime.date,datetime.time)):
                    v=v.isoformat()
                if isinstance(v,str):
                    chars+=len(v)
                    if chars>2_000_000 or len(v)>4096:
                        raise ValueError('Text budget exceeded')
                vals.append(v)
            rows.append(tuple(vals))
        return Dataset(columns,tuple(rows),roles)
    finally:
        book.close()
