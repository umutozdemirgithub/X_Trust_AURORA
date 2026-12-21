import unittest
from unittest.mock import patch
import sys
import io
from xtrust.infrastructure.parquet_contract import decode_parquet

class ParquetGuardTests(unittest.TestCase):
    def test_short(self):
        with self.assertRaises(ValueError): decode_parquet(b'PAR1')
    def test_signature(self):
        with self.assertRaises(ValueError): decode_parquet(b'x'*20)
    def test_footer(self):
        with self.assertRaises(ValueError): decode_parquet(b'PAR1x'+(100).to_bytes(4,'little')+b'PAR1')
    def test_missing_backend(self):
        with patch.dict(sys.modules, {'pyarrow':None}):
            with self.assertRaisesRegex(RuntimeError,'backend unavailable'):
                decode_parquet(b'PAR1x'+(1).to_bytes(4,'little')+b'PAR1')
    def test_budget(self):
        with self.assertRaises(ValueError): decode_parquet(b'x'*4_000_001)

try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:
    pa=None

@unittest.skipIf(pa is None,'PyArrow unavailable')
class ParquetBackendTests(unittest.TestCase):
    def encode(self, table):
        buf=io.BytesIO(); pq.write_table(table,buf); return buf.getvalue()
    def test_roundtrip(self):
        d=decode_parquet(self.encode(pa.table({'id':['001','002'],'x':[1,None]})))
        self.assertEqual(d.rows,(('001',1),('002',None)))
    def test_nested(self):
        with self.assertRaises(ValueError): decode_parquet(self.encode(pa.table({'x':[[1,2]]})))
