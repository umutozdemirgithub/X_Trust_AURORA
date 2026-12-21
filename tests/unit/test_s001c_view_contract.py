import unittest
from pathlib import Path
from xtrust.ui.bootstrap import qml_entry
from xtrust.ui.design_tokens import DARK_MIDNIGHT, LIGHT_CRYSTAL, contrast_ratio


class S001CViewContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qml_dir = qml_entry().parent

    def test_nonzero_palette_saturation(self):
        self.assertNotEqual(DARK_MIDNIGHT, LIGHT_CRYSTAL)
        self.assertNotEqual(DARK_MIDNIGHT.primary, LIGHT_CRYSTAL.primary)

    def test_focus_colors_contrast(self):
        for theme in (DARK_MIDNIGHT, LIGHT_CRYSTAL):
            self.assertGreaterEqual(contrast_ratio(theme.focus, theme.surface), 3)

    def test_chart_rejects_without_provenance(self):
        plot = (self.qml_dir / 'ScientificPlot.qml').read_text()
        self.assertIn('provenance.length > 0', plot)
        self.assertIn('No verified scientific series', plot)

    def test_donut_rejects_without_provenance(self):
        donut = (self.qml_dir / 'ScientificDonut.qml').read_text()
        self.assertIn('provenance.length > 0', donut)
        self.assertIn('No verified distribution', donut)

    def test_table_rejects_without_provenance(self):
        table = (self.qml_dir / 'ScientificDataTable.qml').read_text()
        self.assertIn('provenance.length > 0', table)
        self.assertIn('No validated dataset', table)
        self.assertIn('ListView', table)

    def test_all_qml_components_referenced_by_main(self):
        main = qml_entry().read_text()
        for component in ('ScientificPlot', 'ScientificDonut', 'ScientificDataTable'):
            self.assertIn(component, main)
            self.assertTrue((self.qml_dir / (component + '.qml')).exists())

    def test_latency_receipt_discloses_proxy(self):
        code = (self.qml_dir.parent / 'ui_latency.py').read_text()
        self.assertIn('not_equivalent_to', code)
        self.assertIn('physical_ui_latency_acceptance', code)

    def test_c12_windows_runner_preserves_stages(self):
        runner = (self.qml_dir.parents[3] / 'packaging' / 'qualify_s001c_windows.ps1').read_text()
        self.assertIn('PENDING', runner)
        self.assertIn('qualify_windows.ps1', runner)
        self.assertIn('DPI_MATRIX.json', runner)
