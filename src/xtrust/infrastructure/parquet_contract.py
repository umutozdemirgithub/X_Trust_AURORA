"""Bounded Parquet decoder; callers must enforce scientific isolation."""
import datetime
import io
from ..domain.dataset import Dataset, Role


def decode_parquet(payload: bytes) -> Dataset:
    if type(payload) is not bytes or not 12 <= len(payload) <= 4_000_000:
        raise ValueError('Invalid Parquet byte budget')
    if payload[:4] != b'PAR1' or payload[-4:] != b'PAR1':
        raise ValueError('Invalid Parquet signature')
    footer = int.from_bytes(payload[-8:-4], 'little')
    if not 0 < footer <= min(len(payload)-12, 1_000_000):
        raise ValueError('Invalid Parquet footer budget')
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise RuntimeError('Parquet backend unavailable') from exc
    f = pq.ParquetFile(io.BytesIO(payload), thrift_string_size_limit=1_000_000,
                       thrift_container_size_limit=100_000)
    try:
        m = f.metadata
        if not 1 <= m.num_columns <= 256 or m.num_rows*m.num_columns > 100_000 or m.num_row_groups > 512:
            raise ValueError('Parquet dimensions exceed budget')
        schema = f.schema_arrow
        columns = tuple(schema.names)
        roles = (Role.IGNORE,)*len(columns)
        Dataset(columns, (), roles)
        for field in schema:
            t = field.type
            if not (pa.types.is_boolean(t) or pa.types.is_integer(t) or pa.types.is_floating(t) or pa.types.is_string(t) or pa.types.is_date(t) or pa.types.is_timestamp(t)):
                raise ValueError('Unsupported Parquet type')
        if sum(m.row_group(i).total_byte_size for i in range(m.num_row_groups)) > 16_000_000:
            raise ValueError('Parquet expansion budget exceeded')
        rows = []
        chars = 0
        for batch in f.iter_batches(batch_size=512, use_threads=False):
            for record in batch.to_pylist():
                row = []
                for c in columns:
                    v = record[c]
                    if isinstance(v, (datetime.date, datetime.time)):
                        v = v.isoformat()
                    if isinstance(v, str):
                        chars += len(v)
                        if len(v)>4096 or chars>2_000_000:
                            raise ValueError('Text budget exceeded')
                    row.append(v)
                rows.append(tuple(row))
                if len(rows)*len(columns)>100_000:
                    raise ValueError('Cell budget exceeded')
        return Dataset(columns, tuple(rows), roles)
    finally:
        f.close()
