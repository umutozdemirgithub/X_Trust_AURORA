"""Native Qt entry point; importing this module does not initialize Qt."""
from pathlib import Path
import sys

def qml_entry() -> Path:
    return Path(__file__).resolve().parent / "qml" / "Main.qml"

def main(argv=None) -> int:
    import os
    import time
    import json
    started = time.perf_counter()
    from PySide6.QtCore import QUrl, QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(list(sys.argv if argv is None else argv))
    app.setOrganizationName("X-TRUST")
    app.setApplicationName("X-TRUST AURORA")
    engine = QQmlApplicationEngine()
    from xtrust.ui.bridge import ApplicationBridge
    from xtrust.application.app_state import ApplicationState
    state = ApplicationState()
    bridge = ApplicationBridge(parent=engine, state=state)
    engine.rootContext().setContextProperty("appBridge", bridge)
    from xtrust.ui.job_bridge import JobBridge
    jobs = JobBridge(parent=engine, state=state)
    engine.rootContext().setContextProperty("jobBridge", jobs)
    from xtrust.ui.state_monitor import StateMonitor
    monitor = StateMonitor(state, parent=engine)
    engine.rootContext().setContextProperty("stateMonitor", monitor)
    from xtrust.ui.resource_telemetry import ResourceTelemetry
    telemetry = ResourceTelemetry(parent=engine)
    engine.rootContext().setContextProperty("resourceTelemetry", telemetry)
    from xtrust.ui.dashboard_bridge import DashboardBridge
    dashboard = DashboardBridge(state, parent=engine)
    engine.rootContext().setContextProperty("dashboardBridge", dashboard)
    from PySide6.QtCore import QStandardPaths
    from xtrust.infrastructure.projects import Projects
    from xtrust.ui.project_bridge import ProjectBridge
    import tempfile
    temporary_projects = tempfile.TemporaryDirectory() if os.environ.get("XTRUST_SMOKE_RECEIPT") or os.environ.get("XTRUST_UI_FRAME_RECEIPT") else None
    project_dir = Path(temporary_projects.name) if temporary_projects else Path(os.environ.get("XTRUST_PROJECT_HOME") or QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    project_dir.mkdir(parents=True, exist_ok=True)
    project_bridge = ProjectBridge(Projects(project_dir / "projects.sqlite3"), parent=engine)
    engine.rootContext().setContextProperty("projectBridge", project_bridge)
    if project_bridge.loaded:
        bridge.selectMode(project_bridge.mode)
    engine.load(QUrl.fromLocalFile(str(qml_entry())))
    try:
        if not engine.rootObjects():
            return 2
        benchmark_receipt = os.environ.get("XTRUST_UI_FRAME_RECEIPT")
        if benchmark_receipt:
            from xtrust.ui.ui_latency import UiFrameProbe
            frame_probe = UiFrameProbe(engine.rootObjects()[0], bridge, app, benchmark_receipt)
        receipt = os.environ.get("XTRUST_SMOKE_RECEIPT")
        if receipt:
            def ready():
                screen = app.primaryScreen()
                Path(receipt).write_text(json.dumps({
                    "startup_seconds": time.perf_counter() - started,
                    "logical_dpi": screen.logicalDotsPerInch(),
                    "device_pixel_ratio": screen.devicePixelRatio(),
                    "width": screen.size().width(),
                    "height": screen.size().height()
                }), encoding="utf-8")
                app.quit()
            QTimer.singleShot(0, ready)
        return app.exec()
    finally:
        jobs.close()
