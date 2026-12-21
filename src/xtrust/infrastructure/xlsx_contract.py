"""Bounded XLSX decoder for isolated test inputs; not a scientific gate bypass."""
import io
import datetime
import zipfile
import re
import xml.etree.ElementTree as ET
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
                if name.lower().endswith('.rels'):
                    if any(e.get('TargetMode', '').lower() == 'external' for e in ET.fromstring(raw)):
                        raise ValueError('External relationship unsupported')
                if re.fullmatch(r'xl/worksheets/[^/]+\.xml', name):
                    root = ET.fromstring(raw)
                    for cell in root.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c'):
                        ref = cell.get('r', '')
                        match = re.fullmatch(r'([A-Z]{1,3})([1-9][0-9]{0,6})', ref)
                        if not match:
                            raise ValueError('Invalid cell coordinate')
                        col = 0
                        for letter in match[1]:
                            col = col * 26 + ord(letter) - 64
                        if col > 256 or int(match[2]) > 100001:
                            raise ValueError('Cell coordinate exceeds budget')
                if any(x in name.lower() for x in ('vbaproject','externallinks/','embeddings/','activex/')):
                    raise ValueError('Unsupported active or external content')
    except (zipfile.BadZipFile, RuntimeError, ET.ParseError) as exc:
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
        header=next(it, ())
        if any(c.data_type in ('f','e') for c in header):
            raise ValueError('Formula or error header unsupported')
        columns=tuple(c.value for c in header)
        roles=(Role.IGNORE,)*len(columns)
        Dataset(columns, (), roles)
        rows=[]
        chars=0
        for row in it:
            if (len(rows)+1)*len(columns)>100_000:
                raise ValueError('Dataset exceeds cell budget')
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
