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
    def test_formula_header(self):
        with self.assertRaises(ValueError): decode_xlsx(self.make([['=1+1'],[2]]),sheet='Data')
    def test_external_hyperlink(self):
        b=Workbook(); w=b.active; w.title='Data'; w['A1']='x'; w['A2']='link'; w['A2'].hyperlink='https://example.com'; s=io.BytesIO(); b.save(s); b.close()
        with self.assertRaises(ValueError): decode_xlsx(s.getvalue(),sheet='Data')
    def test_hidden_far_coordinate(self):
        import zipfile
        source=self.make([['x'],[2]])
        out=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(source)) as a, zipfile.ZipFile(out,'w') as b:
            for n in a.namelist():
                raw=a.read(n)
                if n=='xl/worksheets/sheet1.xml': raw=raw.replace(b'r="A2"',b'r="XFD2"')
                b.writestr(n,raw)
        with self.assertRaises(ValueError): decode_xlsx(out.getvalue(),sheet='Data')
