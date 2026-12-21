"""Native Qt entry point; importing this module does not initialize Qt."""
from pathlib import Path
import sys

def qml_entry() -> Path:
    return Path(__file__).resolve().parent / "qml" / "Main.qml"

def main(argv=None) -> int:
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(list(sys.argv if argv is None else argv))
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
    engine.load(QUrl.fromLocalFile(str(qml_entry())))
    try:
        if not engine.rootObjects():
            return 2
        return app.exec()
    finally:
        jobs.close()
