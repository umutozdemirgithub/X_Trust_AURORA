import io
import unittest
import datetime
from xtrust.infrastructure.xlsx_contract import decode_xlsx
try:
    from openpyxl import Workbook
except ImportError:
    Workbook=None

@unittest.skipIf(Workbook is None,'optional XLSX backend unavailable')
class XLSXTests(unittest.TestCase):
    def make(self, rows):
        b=Workbook(); w=b.active; w.title='Data'
        for row in rows: w.append(row)
        s=io.BytesIO(); b.save(s); b.close(); return s.getvalue()
    def test_types(self):
        d=decode_xlsx(self.make([['id','x','date'],['001',2,datetime.date(2026,1,1)]]),sheet='Data')
        self.assertEqual(d.rows,(('001',2,'2026-01-01T00:00:00'),))
    def test_formula(self):
        with self.assertRaises(ValueError): decode_xlsx(self.make([['x'],['=1+1']]),sheet='Data')
    def test_sheet(self):
        with self.assertRaises(ValueError): decode_xlsx(self.make([['x']]),sheet='Other')
    def test_bad_header(self):
        with self.assertRaises(ValueError): decode_xlsx(self.make([['x','x']]),sheet='Data')
    def test_bad_archive(self):
        with self.assertRaises(ValueError): decode_xlsx(b'bad',sheet='Data')
    def test_missing(self):
        self.assertEqual(decode_xlsx(self.make([['a','b'],[1,None]]),sheet='Data').rows,((1,None),))
