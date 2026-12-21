import unittest
from importlib.util import find_spec
from xtrust.application.report_export import synthetic_render

class RenderTests(unittest.TestCase):
    def test_invalid_format(self):
        with self.assertRaises(ValueError): synthetic_render('KDE', 'html')
    def test_invalid_view(self):
        with self.assertRaises(ValueError): synthetic_render('unknown', 'png')
    @unittest.skipUnless(find_spec('matplotlib'), 'Matplotlib unavailable')
    def test_png(self):
        from PIL import Image
        from io import BytesIO
        for view in ('Histogram','KDE','ECDF','Normal Q-Q','Correlation'):
            with self.subTest(view=view):
                with Image.open(BytesIO(synthetic_render(view,'png'))) as im:
                    self.assertEqual(im.size,(1200,720))
                    self.assertIn('NOT PROJECT DATA',im.info['Description'])
                    im.verify()
    @unittest.skipUnless(find_spec('matplotlib'), 'Matplotlib unavailable')
    def test_pdf(self):
        for view in ('Histogram','KDE','ECDF','Normal Q-Q','Correlation'):
            with self.subTest(view=view):
                raw=synthetic_render(view,'pdf')
                self.assertTrue(raw.startswith(b'%PDF-'))
                self.assertTrue(raw.rstrip().endswith(b'%%EOF'))
                self.assertEqual(raw,synthetic_render(view,'pdf'))
