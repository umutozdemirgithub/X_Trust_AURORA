import unittest
from xml.etree import ElementTree as ET
from xtrust.application.report_export import synthetic_svg, export_project_report

class ExportTests(unittest.TestCase):
    def test_all_views(self):
        for view in ('Histogram','KDE','ECDF','Normal Q-Q','Correlation'):
            with self.subTest(view=view):
                raw=synthetic_svg(view)
                self.assertEqual(ET.fromstring(raw).tag,'{http://www.w3.org/2000/svg}svg')
                self.assertIn(b'NOT PROJECT DATA',raw)
                self.assertEqual(raw,synthetic_svg(view))
    def test_scatter(self):
        self.assertIn(b'<circle',synthetic_svg('Correlation'))
        self.assertNotIn(b'<polyline',synthetic_svg('Correlation'))
    def test_invalid(self):
        with self.assertRaises(ValueError): synthetic_svg('<script>')
    def test_blocked(self):
        with self.assertRaises(PermissionError): export_project_report(None)
