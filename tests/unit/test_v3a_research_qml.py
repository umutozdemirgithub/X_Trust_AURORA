"""Actual QML signal, real sealed project worker, and persisted result."""
import os
import subprocess
import sys
from pathlib import Path

def test_native_research_run():
    result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--probe'],
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',
            PYTHONPATH=os.pathsep.join(filter(None,(
                str(Path(__file__).resolve().parents[2]),
                str(Path(__file__).resolve().parents[2]/'src'),
                os.environ.get('PYTHONPATH',''))))),
        capture_output=True,timeout=75)
    assert result.returncode==0,result.stderr.decode(errors='replace')+result.stdout.decode(errors='replace')
    assert b'RESEARCH_QML_OK' in result.stdout

def probe():
    import tempfile, time
    from types import SimpleNamespace
    from PySide6.QtCore import QUrl,QObject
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
    from xtrust.ui.project_bridge import ProjectBridge
    from xtrust.ui.scientific_bridge import ScientificBridge
    from tests.unit.test_v3a_research_studio import project
    QQuickStyle.setStyle('Basic')
    app=QGuiApplication([])
    app.setOrganizationName('X-TRUST Test')
    app.setApplicationName('V3A Research QML')
    engine=QQmlApplicationEngine()
    with tempfile.TemporaryDirectory() as tmp:
        gen=project.__wrapped__(SimpleNamespace(mktemp=lambda _:Path(tmp)))
        old,args,vault=next(gen)
        try:
            p=ProjectBridge(args[0],parent=engine)
            assert p.open(args[1])
            state=ApplicationState()
            b=ApplicationBridge(parent=engine,state=state)
            jobs=JobBridge(parent=engine,state=state)
            sci=ScientificBridge(parent=engine,project_bridge=p)
            sci.setTrustedLocal(True)
            for name,value in dict(appBridge=b,jobBridge=jobs,stateMonitor=StateMonitor(state,parent=engine),
                resourceTelemetry=ResourceTelemetry(parent=engine),dashboardBridge=DashboardBridge(state,parent=engine),
                projectBridge=p,scientificBridge=sci).items():
                engine.rootContext().setContextProperty(name,value)
            engine.load(QUrl.fromLocalFile(str(qml_entry())))
            assert engine.rootObjects()
            root=engine.rootObjects()[0]
            b.navigate('Data Analysis')
            schema=sci.workbenchExecute('Strict Schema Definition','sealed_schema','{"vault":"'+vault+'"}')['result']['columns']
            root.setProperty('activeSchema',schema);root.setProperty('activeVault',vault)
            QTest.qWait(200)
            def find(name):
                obj=root.findChild(QObject,name)
                if obj is None:
                    def walk(item):
                        if item.objectName()==name: return item
                        for child in item.childItems():
                            found=walk(child)
                            if found is not None: return found
                    obj=walk(root.contentItem())
                assert obj is not None,name
                return obj
            find('researchStudioToggle').clicked.emit();QTest.qWait(100)
            family=find('researchFamily');method=find('researchMethod')
            assert family.property('count')==25
            family.setProperty('currentIndex',1);QTest.qWait(100)
            method.setProperty('currentIndex',2);QTest.qWait(100)
            assert method.property('currentText')=='proportion_precision_sample_size'
            find('researchParameter_margin').setProperty('text','0.05')
            find('researchRun').clicked.emit();QTest.qWait(100)
            assert '385' in find('researchResult').property('text')
            family.setProperty('currentIndex',0);QTest.qWait(100)
            method.setProperty('currentIndex',1);QTest.qWait(100)
            assert method.property('currentText')=='distribution_profile'
            binding=find('researchBinding_values')
            for i in range(binding.property('count')):
                binding.setProperty('currentIndex',i)
                if binding.property('currentText')=='x':break
            assert binding.property('currentText')=='x'
            assert find('researchRun').property('enabled')
            find('researchRun').clicked.emit()
            deadline=time.monotonic()+45
            while time.monotonic()<deadline and not sci.researchHistory(vault):
                QTest.qWait(100)
            history=sci.researchHistory(vault)
            assert len(history)==1,find('researchNotice').property('text')
            result=sci.researchRead(history[0])
            assert result['output']['receipt']['payload']['method']=='distribution_profile'
            assert 'TRAIN_CAPSULE_INTERNAL' in find('researchResult').property('text')
            sci.setTrustedLocal(False);QTest.qWait(100)
            assert not find('researchRun').property('enabled')
            root.close();jobs.close();sci.workbench.close()
            print('RESEARCH_QML_OK')
        finally:
            gen.close()

if __name__=='__main__' and '--probe' in sys.argv:
    probe()
