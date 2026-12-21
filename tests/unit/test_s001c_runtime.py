"""Native Qt contracts: these run on Windows/PySide6, skip only when Qt unavailable."""
import importlib.util
import unittest

HAS_QT = importlib.util.find_spec("PySide6") is not None


@unittest.skipUnless(HAS_QT, "PySide6 unavailable in current environment")
class S001CRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QCoreApplication
        cls._app = QCoreApplication.instance() or QCoreApplication([])

    def test_dashboard_gate_names_and_initial_states(self):
        from xtrust.application.app_state import ApplicationState
        from xtrust.ui.dashboard_bridge import DashboardBridge
        bridge = DashboardBridge(ApplicationState())
        try:
            self.assertEqual(len(bridge.gates), 7)
            self.assertTrue(all(g["status"] == "NOT RUN" for g in bridge.gates))
            self.assertFalse(bridge.hasScientificData)
        finally:
            bridge._timer.stop()

    def test_dashboard_kpis_are_empty(self):
        from xtrust.application.app_state import ApplicationState
        from xtrust.ui.dashboard_bridge import DashboardBridge
        bridge = DashboardBridge(ApplicationState())
        try:
            self.assertEqual(len(bridge.scientificKpis), 4)
            self.assertTrue(all(k["value"] == "—" for k in bridge.scientificKpis))
        finally:
            bridge._timer.stop()

    def test_dashboard_observes_real_state_changes(self):
        from xtrust.application.app_state import ApplicationState
        from xtrust.ui.dashboard_bridge import DashboardBridge
        state = ApplicationState()
        bridge = DashboardBridge(state)
        try:
            state.update("mode", "Expert")
            bridge.refresh()
            self.assertEqual(bridge.mode, "Expert")
        finally:
            bridge._timer.stop()

    def test_telemetry_cannot_report_fabricated_gpu(self):
        from xtrust.ui.resource_telemetry import ResourceTelemetry
        telemetry = ResourceTelemetry()
        try:
            self.assertEqual(telemetry.gpu, "N/A")
            self.assertTrue(telemetry.cpu == "N/A" or "% host" in telemetry.cpu)
        finally:
            telemetry._timer.stop()

    def test_telemetry_error_reason_is_readable(self):
        from xtrust.ui.resource_telemetry import ResourceTelemetry
        telemetry = ResourceTelemetry()
        try:
            self.assertIsInstance(telemetry.reason, str)
            self.assertIsInstance(telemetry.disk, str)
        finally:
            telemetry._timer.stop()
