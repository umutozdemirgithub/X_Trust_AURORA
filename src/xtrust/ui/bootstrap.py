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
    temporary_projects = tempfile.TemporaryDirectory() if os.environ.get("XTRUST_SMOKE_RECEIPT") or os.environ.get("XTRUST_UI_FRAME_RECEIPT") or os.environ.get("XTRUST_DIAGNOSTIC_RECEIPT") or os.environ.get("XTRUST_CHECKPOINT_RECEIPT") or os.environ.get("XTRUST_WORKBENCH_RECEIPT") else None
    project_dir = Path(temporary_projects.name) if temporary_projects else Path(os.environ.get("XTRUST_PROJECT_HOME") or QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    project_dir.mkdir(parents=True, exist_ok=True)
    project_bridge = ProjectBridge(Projects(project_dir / "projects.sqlite3"), parent=engine)
    engine.rootContext().setContextProperty("projectBridge", project_bridge)
    if project_bridge.loaded:
        bridge.selectMode(project_bridge.mode)
    from xtrust.ui.scientific_bridge import ScientificBridge
    scientific = ScientificBridge(parent=engine, project_bridge=project_bridge)
    engine.rootContext().setContextProperty("scientificBridge", scientific)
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
        workbench_receipt = os.environ.get("XTRUST_WORKBENCH_RECEIPT")
        if workbench_receipt:
            def probe_workbench():
                from PySide6.QtCore import QObject
                try:
                    root = engine.rootObjects()[0]
                    from xtrust.domain.data_intelligence import MODULES_V22
                    from xtrust.domain.workbench_catalog import actions
                    for m in MODULES_V22:
                        for tab in m.tabs:
                            info=scientific.workbenchStatus(tab)
                            for route in info['routes']:
                                if scientific.workbenchExecute(tab,route['action'],'{}')['status']!='BLOCKED':
                                    raise RuntimeError('Access check not fail-closed')
                    module_picker=root.findChild(QObject,'workbenchModulePicker')
                    tab_picker=root.findChild(QObject,'workbenchTabPicker')
                    picker=root.findChild(QObject,'workbenchAction')
                    button=root.findChild(QObject,'workbenchAccessCheck')
                    label=root.findChild(QObject,'workbenchAccessResult')
                    if any(item is None for item in (module_picker,tab_picker,picker,button,label)):
                        raise RuntimeError('Workbench controls unavailable')
                    nav_count=0
                    for workspace,module in [('Data Hub','Data Hub'),('Scientific Data Analysis','Data Analysis')]:
                        if not bridge.navigate(module):raise RuntimeError('Navigation failed')
                        app.processEvents()
                        groups=[m for m in MODULES_V22 if m.workspace==workspace]
                        for gi,group in enumerate(groups):
                            module_picker.setProperty('currentIndex',gi);app.processEvents()
                            if module_picker.property('currentText')!=group.title:raise RuntimeError('Module navigation mismatch')
                            for ti,tab in enumerate(group.tabs):
                                tab_picker.setProperty('currentIndex',ti);app.processEvents()
                                if tab_picker.property('currentText')!=tab or not picker.property('currentText'):
                                    raise RuntimeError('Tab navigation mismatch')
                                button.clicked.emit();app.processEvents()
                                if not str(label.property('text')).startswith('BLOCKED'):
                                    raise RuntimeError('Workbench action did not report denial')
                                nav_count+=1
                    Path(workbench_receipt).write_text(json.dumps({
                        'catalog_tabs':sum(len(m.tabs) for m in MODULES_V22),
                        'routed_tabs':sum(bool(actions(t)) for m in MODULES_V22 for t in m.tabs),
                        'actual_qml_action_signal':'BLOCKED','qml_tabs_checked':nav_count,'production_access':'BLOCKED',
                        'physical_acceptance':'PENDING'}),encoding='utf-8')
                    app.quit()
                except Exception:
                    app.exit(8)
            QTimer.singleShot(200,probe_workbench)
        diagnostic_receipt = os.environ.get("XTRUST_DIAGNOSTIC_RECEIPT")
        if diagnostic_receipt:
            # Exercise the actual frozen EXE worker, not only the source tests.
            from xtrust.domain.state import JobState
            probe = QTimer()
            probe.setInterval(50)
            phase = ["complete", time.monotonic(), None]
            def diagnostic_probe():
                if time.monotonic() - phase[1] > 30:
                    app.exit(4)
                    return
                if phase[0] == "complete" and not jobs.busy:
                    if jobs.status != JobState.COMPLETED.value:
                        app.exit(5)
                        return
                    phase[:] = ["cancel", time.monotonic(), None]
                    jobs.start()
                elif phase[0] == "cancel" and jobs.progress > 0 and phase[2] is None:
                    phase[2] = time.monotonic()
                    jobs.cancel()
                elif phase[0] == "cancel" and not jobs.busy:
                    if jobs.status != JobState.CANCELLED.value or phase[2] is None:
                        app.exit(6)
                        return
                    elapsed = time.monotonic() - phase[2]
                    Path(diagnostic_receipt).write_text(json.dumps({
                        "completed": True, "cancelled": True,
                        "terminal_latency_seconds": elapsed,
                        "scientific_execution": "BLOCKED",
                        "os_isolation": "NOT_QUALIFIED"
                    }), encoding="utf-8")
                    app.quit()
            jobs.start()
            probe.timeout.connect(diagnostic_probe)
            probe.start()
        checkpoint_receipt = os.environ.get("XTRUST_CHECKPOINT_RECEIPT")
        if checkpoint_receipt:
            def checkpoint_probe():
                try:
                    if not project_bridge.create("Recovery probe", "Expert"):
                        raise RuntimeError("Create failed")
                    project_bridge.edit("Draft")
                    if not project_bridge.exportCheckpoint():
                        raise RuntimeError("Export failed")
                    from xtrust.infrastructure.project_checkpoint import ProjectCheckpoints
                    target = ProjectCheckpoints(Projects(project_dir / "restore-probe.sqlite3"))
                    path, sha = project_bridge.checkpointPath, project_bridge.checkpointDigest
                    result = target.dry_run(path, sha)
                    restored = target.restore(path, sha)
                    if target.projects.draft(restored["project"], restored["revision"]) != "Draft":
                        raise RuntimeError("Draft mismatch")
                    try:
                        target.restore(path, sha)
                    except ValueError:
                        pass
                    else:
                        raise RuntimeError("Existing project overwritten")
                    Path(checkpoint_receipt).write_text(json.dumps({
                        "scope": result["scope"], "roundtrip": True,
                        "overwrite_blocked": True, "scientific_execution": "BLOCKED",
                        "second_pc": "NOT_RUN"
                    }), encoding="utf-8")
                    app.quit()
                except Exception:
                    app.exit(7)
            QTimer.singleShot(0, checkpoint_probe)
        return app.exec()
    finally:
        scientific.workbench.close()
        jobs.close()
