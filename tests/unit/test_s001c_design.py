import unittest
from xtrust.ui.bootstrap import qml_entry
from xtrust.ui.design_tokens import DARK_MIDNIGHT, LIGHT_CRYSTAL, SPACING, contrast_ratio
from xtrust.navigation import GROUPS, MODULES


class S001CDesignTests(unittest.TestCase):
    def test_six_groups_sixteen_modules(self):
        self.assertEqual(len(GROUPS), 6)
        self.assertEqual(len(MODULES), 16)
        self.assertEqual(len(MODULES), len(set(MODULES)))

    def test_dark_light_text_contrast_wcag_aa(self):
        for theme in (DARK_MIDNIGHT, LIGHT_CRYSTAL):
            self.assertGreaterEqual(contrast_ratio(theme.text, theme.surface), 4.5)
            self.assertGreaterEqual(contrast_ratio(theme.muted, theme.surface), 4.5)

    def test_spacing_scale(self):
        self.assertEqual(tuple(sorted(SPACING)), SPACING)

    def test_qml_has_no_fabricated_science(self):
        source = qml_entry().read_text(encoding="utf-8")
        self.assertIn("scientific engine not connected", source)
        self.assertIn("No verified run metrics", source)
        self.assertIn("dashboardBridge.scientificKpis", source)
        self.assertIn("dashboardBridge.gates", source)

    def test_accessibility_and_motion_controls(self):
        source = qml_entry().read_text(encoding="utf-8")
        for fragment in ('Accessible.name:', 'reducedMotion', 'activeFocus', 'Shortcut', 'window.auroraEnabled = !window.auroraEnabled'):
            self.assertIn(fragment, source)

    def test_live_telemetry_is_not_hardcoded(self):
        source = qml_entry().read_text(encoding="utf-8")
        self.assertIn("resourceTelemetry.cpu", source)
        self.assertIn("resourceTelemetry.ram", source)
        self.assertIn("resourceTelemetry.gpu", source)

    def test_responsive_thresholds(self):
        source = qml_entry().read_text(encoding="utf-8")
        self.assertIn("width < 1050", source)
        self.assertIn("width < 780", source)
        self.assertIn("ScrollView", source)

    def test_component_defined(self):
        source = qml_entry().read_text(encoding="utf-8")
        self.assertIn("component SurfaceCard", source)

    def test_bootstrap_exposes_projections(self):
        source = (qml_entry().parent.parent / "bootstrap.py").read_text(encoding="utf-8")
        self.assertIn('"resourceTelemetry"', source)
        self.assertIn('"dashboardBridge"', source)
