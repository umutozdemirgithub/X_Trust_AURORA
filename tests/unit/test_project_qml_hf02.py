import os
import subprocess
import sys
import unittest
from pathlib import Path

class ProjectQmlTests(unittest.TestCase):
    def test_create_edit_save_through_native_qml_signals(self):
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--probe'],
                                env=env, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        self.assertIn(b'signal integration: PASS', result.stdout)


def probe():
    from pathlib import Path
    import tempfile
    from PySide6.QtCore import QUrl, QObject, QMetaObject, Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuickControls2 import QQuickStyle
    from PySide6.QtTest import QTest
    from xtrust.ui.bootstrap import qml_entry
    from xtrust.ui.bridge import ApplicationBridge
    from xtrust.application.app_state import ApplicationState
    from xtrust.ui.job_bridge import JobBridge
    from xtrust.ui.state_monitor import StateMonitor
    from xtrust.ui.resource_telemetry import ResourceTelemetry
    from xtrust.ui.dashboard_bridge import DashboardBridge
    from xtrust.infrastructure.projects import Projects
    from xtrust.ui.project_bridge import ProjectBridge
    QQuickStyle.setStyle('Basic')
    app=QGuiApplication([])
    app.setOrganizationName('X-TRUST Test')
    app.setApplicationName('QML isolated smoke')
    engine=QQmlApplicationEngine()
    state=ApplicationState()
    with tempfile.TemporaryDirectory() as d:
        b=ProjectBridge(Projects(Path(d)/'db'))
        jobs=JobBridge(parent=engine,state=state)
        context={'appBridge':ApplicationBridge(parent=engine,state=state),'jobBridge':jobs,'stateMonitor':StateMonitor(state,parent=engine),'resourceTelemetry':ResourceTelemetry(parent=engine),'dashboardBridge':DashboardBridge(state,parent=engine),'projectBridge':b}
        for name,value in context.items(): engine.rootContext().setContextProperty(name,value)
        engine.load(QUrl.fromLocalFile(str(qml_entry())))
        root=engine.rootObjects()[0]; QTest.qWait(150)
        field=root.findChild(QObject,'projectName')
        assert field is not None
        field.setProperty('text','Solar')
        assert QMetaObject.invokeMethod(root.findChild(QObject,'projectCreate'),'clicked')
        QTest.qWait(100)
        assert b.loaded and b.name=='Solar', (b.loaded,b.status)
        field.setProperty('text','PV')
        assert QMetaObject.invokeMethod(field,'textEdited')
        QTest.qWait(100)
        assert b.hasDraft and b.editName=='PV',b.status
        assert QMetaObject.invokeMethod(root.findChild(QObject,'projectSave'),'clicked')
        QTest.qWait(100)
        assert b.name=='PV' and not b.hasDraft,b.status
        print('Native QML project create/edit/save signal integration: PASS')
        root.close(); jobs.close()


if __name__ == '__main__' and '--probe' in sys.argv:
    probe()
