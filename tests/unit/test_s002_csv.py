import unittest
from xtrust.domain.csv_contract import decode_csv
from xtrust.domain.dataset import Role

class CSVContractTests(unittest.TestCase):
    def test_preserve(self):
        d=decode_csv(b'\xef\xbb\xbfid,x\r\n001,"a,b"\r\n002,\r\n')
        self.assertEqual(d.rows,(('001','a,b'),('002',None)))
        self.assertEqual(d.roles,(Role.IGNORE,Role.IGNORE))
    def test_delimiter(self):
        self.assertEqual(decode_csv(b'a;b\n1;2',delimiter=';').rows,(('1','2'),))
    def test_multiline(self):
        self.assertEqual(decode_csv(b'a\n"x\ny"').rows,(('x\ny',),))
    def test_invalid(self):
        for raw in (b'',b'\xff',b'a\x00',b'a,a\n1,2',b'a,b\n1',b'a\n"bad',b'\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): decode_csv(raw)
    def test_limits(self):
        for raw in (b'a\n'+b'x'*4097,b'a\n'+b'x\n'*100001,b'x'*4000001):
            with self.assertRaises(ValueError): decode_csv(raw)
    def test_no_evaluation(self):
        self.assertEqual(decode_csv(b'a\n=1+1').rows,(('=1+1',),))
    def test_header_only(self):
        self.assertEqual(decode_csv(b'a,b').rows,())
    def test_invalid_delimiter(self):
        with self.assertRaises(ValueError): decode_csv(b'a',delimiter='|')
