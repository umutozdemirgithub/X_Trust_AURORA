"""HF02 combined custody, preprocessing and actual worker/GUI integration tests."""
import json
import os
from pathlib import Path
import subprocess
import sys
import pytest

from xtrust.application.custodian_keys import create_protected_keys, public_pair, verify_key_pair
from xtrust.application.project_workbench import ProjectWorkbench
from xtrust.domain.artifacts import digest
from xtrust.infrastructure.projects import Projects

PASS_A = 'validation research key 123'
PASS_B = 'test research key 456'


def test_protected_key_lifecycle(tmp_path):
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    with pytest.raises(ValueError):
        create_protected_keys(tmp_path, PASS_A, PASS_A)
    with pytest.raises(ValueError):
        create_protected_keys(tmp_path, 'short', PASS_B)
    assert not list(tmp_path.iterdir())
    created = create_protected_keys(tmp_path, PASS_A, PASS_B)
    a,b = [created['keys'][role] for role in ('validation','test')]
    assert created['protection'] in ('POSIX_MODE_VERIFIED','WINDOWS_NTFS_ACL_VERIFIED')
    assert public_pair(a['public'], b['public'])['validation']['fingerprint'] == a['fingerprint']
    for entry, password in ((a,PASS_A),(b,PASS_B)):
        raw = Path(entry['private']).read_bytes()
        assert raw.startswith(b'-----BEGIN ENCRYPTED PRIVATE KEY-----')
        with pytest.raises(TypeError):
            load_pem_private_key(raw,password=None)
        assert verify_key_pair(entry['private'],entry['public'],password)['status']=='MATCH'
        assert password.encode() not in raw
    with pytest.raises(ValueError):
        verify_key_pair(a['private'],a['public'],PASS_B)
    with pytest.raises(ValueError):
        verify_key_pair(a['private'],b['public'],PASS_A)
    with pytest.raises(ValueError):
        public_pair(a['public'],a['public'])
    manifest = Path(created['directory'])/'custody_public_manifest.json'
    assert json.loads(manifest.read_text())['independent_custody_qualified'] is False
    assert PASS_A not in manifest.read_text() and PASS_B not in manifest.read_text()


def test_shared_preprocessing_fit_excludes_validation():
    import numpy as np
    from xtrust.domain.preprocessing import build_transformer
    transformer=build_transformer([0],[1])
    train=np.array([[1.,'a'],[3.,'b'],[np.nan,'b']],dtype=object)
    validation=np.array([[1000000.,'never_seen'],[np.nan,'never_seen']],dtype=object)
    transformer.fit(train)
    numeric=transformer.named_transformers_['numeric']
    categorical=transformer.named_transformers_['categorical']
    assert numeric.named_steps['impute'].statistics_[0] == 2
    assert numeric.named_steps['scale'].mean_[0] == 2
    assert set(categorical.named_steps['encode'].categories_[0])=={'a','b'}
    transformed=transformer.transform(validation)
    if hasattr(transformed,'toarray'): transformed=transformed.toarray()
    assert transformed.shape==(2,3)
    assert np.all(transformed[:,1:]==0)
    assert numeric.named_steps['scale'].mean_[0] == 2


def test_scoped_preprocessing_and_protected_final_end_to_end(tmp_path):
    key=create_protected_keys(tmp_path,PASS_A,PASS_B)['keys']
    projects=Projects(tmp_path/'project.sqlite')
    project=projects.create('HF02 synthetic')
    scope=(projects,project['project'],project['revision'])
    wb=ProjectWorkbench(trusted_local=True)
    def run(tab, action, **args): return wb.execute(*scope,tab,action,json.dumps(args))
    try:
        data=tmp_path/'data.csv'
        data.write_text('x,y,t,secret\n'+''.join(f'{i},{3*i+7},{i},PRIVATE_{i}\n' for i in range(100)))
        result=run('Local & File Upload','import_sealed_csv',path=str(data),sha256=digest(data.read_bytes()),
                   roles=['feature','target','time','sensitive'],kinds=['integer','integer','integer','text'],
                   method='temporal',validation_public_pem=Path(key['validation']['public']).read_text(),
                   test_public_pem=Path(key['test']['public']).read_text())
        vault=result['vault']
        assert wb.list_sealed(*scope)==[vault]
        audit=wb.preprocessing_audit(*scope,vault)
        assert audit['scope']=='TRAIN_ONLY' and audit['train_rows']==60
        assert audit['validation_rows']==audit['test_rows']==20
        assert audit['features'][0]['name']=='x' and not audit['blockers']
        assert 'secret' not in json.dumps(audit) and 'rows' not in audit
        assert audit['cv_methods']==['walk_forward']
        with pytest.raises(PermissionError):
            wb.preprocessing_draft(*scope,vault,problem='regression',method='kfold',folds=3,metrics=['mae'],seed=42,gap=0)
        draft=wb.preprocessing_draft(*scope,vault,problem='regression',method='walk_forward',folds=3,metrics=['mae'],seed=42,gap=1)
        assert len(draft['folds'])==3 and draft['holdout_access']=='BLOCKED'
        assert all('train' not in fold and 'validation' not in fold for fold in draft['folds'])
        reg=run('Artifact & Run Binding','sealed_cv_register',protocol=draft['protocol'],models=['dummy','ridge'],primary_metric='mae')
        job=run('Ingestion & Validation Queue','sealed_cv_run_registered',registration=reg['registration'])['job']
        assert wb._core._queue().wait(job,60)['state']=='COMPLETED'
        saved=run('Ingestion & Validation Queue','sealed_cv_collect',job=job)
        review=run('Smart Advisor Health Checks','sealed_cv_registered_report',artifact=saved['artifact'])
        assert review['payload']['g04_g07']=='LOCKED'
        selection=run('Artifact & Run Binding','sealed_selection_record',artifact=saved['artifact'],model='ridge')
        lock=run('Artifact & Run Binding','sealed_lock_draft',selection=selection['selection'])
        rv=run('Artifact & Run Binding','sealed_lock_review',lock_draft=lock['lock_draft'])
        approval=run('Artifact & Run Binding','sealed_approve_prefix',lock_draft=lock['lock_draft'],review_sha256=rv['sha256'],confirm=True)['approval']
        with pytest.raises(ValueError):
            wb.protected_final(*scope,approval,key['test']['private'],PASS_B,False)
        with pytest.raises(ValueError):
            wb.protected_final(*scope,approval,key['test']['private'],PASS_A,True)
        with pytest.raises(PermissionError):
            wb.protected_final(*scope,approval,key['validation']['private'],PASS_A,True)
        final=wb.protected_final(*scope,approval,key['test']['private'],PASS_B,True)
        assert final['payload']['test_rows']==20
        with pytest.raises(PermissionError):
            wb.protected_final(*scope,approval,key['test']['private'],PASS_B,True)
        assert run('Artifact & Run Binding','sealed_archive',artifact=final['artifact'])['g07']
        wb.trusted_local=False
        with pytest.raises(PermissionError):
            wb.list_sealed(*scope)
        wb.trusted_local=True
        other=projects.create('Unrelated')
        foreign=(projects,other['project'],other['revision'])
        assert wb.list_sealed(*foreign)==[]
        with pytest.raises(PermissionError):
            wb.preprocessing_audit(*foreign,vault)
    finally:
        wb.close()


def test_batch_stop_keeps_current_job():
    from xtrust.application.batch_runner import BatchRunner
    calls=[]
    runner=BatchRunner(lambda t,a,p:(calls.append(a) or {'status':'COMPLETED','result':{'job':a}}),
                       lambda j:{'status':'COMPLETED','result':{'state':'COMPLETED','result':{'method':j}}})
    runner.start('tab',[{'action':a,'status':'READY','parameters':{}} for a in ('a','b','c')])
    runner.tick()
    runner.stop_pending()
    for _ in range(4): out=runner.tick()
    assert calls==['a']
    assert [r['status'] for r in out['rows']]==['COMPLETED','NOT_RUN','NOT_RUN']
    assert not out['running']


def test_native_guided_workflow():
    result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--qml-probe'],
                          env=dict(os.environ, QT_QPA_PLATFORM='offscreen'),capture_output=True,timeout=100)
    assert result.returncode==0, result.stdout.decode(errors='replace')+'\n'+result.stderr.decode(errors='replace')
    assert b'HF02 QML guided workflow PASS' in result.stdout


def qml_probe(routes_only=False):
    import tempfile
    import time
    from PySide6.QtCore import QObject, QUrl, QMetaObject, QSettings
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
    QQuickStyle.setStyle('Basic')
    app=QGuiApplication([])
    app.setOrganizationName('X-TRUST TEST HF02')
    app.setApplicationName('Integrated QML probe')
    with tempfile.TemporaryDirectory() as d:
        root_path=Path(d)
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,d)
        engine=QQmlApplicationEngine()
        state=ApplicationState()
        project=ProjectBridge(Projects(root_path/'project.db'),parent=engine)
        scientific=ScientificBridge(parent=engine,project_bridge=project)
        bridge=ApplicationBridge(parent=engine,state=state)
        jobs=JobBridge(parent=engine,state=state)
        ctx={'appBridge':bridge,'jobBridge':jobs,'stateMonitor':StateMonitor(state,parent=engine),
             'resourceTelemetry':ResourceTelemetry(parent=engine),'dashboardBridge':DashboardBridge(state,parent=engine),
             'projectBridge':project,'scientificBridge':scientific}
        for name,value in ctx.items(): engine.rootContext().setContextProperty(name,value)
        errors=[]
        engine.warnings.connect(lambda warnings:errors.extend(w.toString() for w in warnings))
        engine.load(QUrl.fromLocalFile(str(qml_entry())))
        assert engine.rootObjects(),errors
        root=engine.rootObjects()[0]
        def get(name):
            item=root.findChild(QObject,name)
            if item is None:
                pending=[root.contentItem()]
                while pending:
                    child=pending.pop()
                    if child.objectName()==name:
                        item=child; break
                    pending.extend(child.childItems())
            assert item is not None, name
            return item
        def click(name):
            item=get(name)
            assert item.property('enabled'),name
            assert QMetaObject.invokeMethod(item,'clicked'),name
            QTest.qWait(80)
        def variant(value):
            return value.toVariant() if hasattr(value,'toVariant') else value
        def wait_for(predicate,seconds=60):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                QTest.qWait(100)
                if predicate(): return
            raise AssertionError('Timed out')
        try:
            assert project.create('HF02 UI','Smart Guided')
            scientific.setTrustedLocal(True)
            bridge.navigate('Data Hub')
            QTest.qWait(100)
            p=root_path/'synthetic.csv'
            if routes_only:
                p.write_text('x,z,description,y,t\n'+''.join(f'{i+2*(i%2)},{(i*i)%97},{["cat","dog","bird"][i%3]},{i%2},{i}\n' for i in range(100)))
            else:
                p.write_text('x,y\n'+''.join(f'{i},{3*i+7}\n' for i in range(100)))
            guided=get('guidedImportPanel')
            guided.selectDataset(QUrl.fromLocalFile(str(p)))
            QTest.qWait(150)
            click('continueRoles')
            get('rolePicker_0').setProperty('currentIndex',1)
            get('rolePicker_1').setProperty('currentIndex',1 if routes_only else 2)
            if routes_only:
                get('rolePicker_2').setProperty('currentIndex',1)
                get('rolePicker_3').setProperty('currentIndex',2)
                get('rolePicker_4').setProperty('currentIndex',5)
            QTest.qWait(100)
            click('continueProtection')
            if routes_only: get('splitMethod').setProperty('currentIndex',3)
            generated=scientific.createProtectedKeys(QUrl.fromLocalFile(d),PASS_A,PASS_B,True)
            assert generated['status']=='READY',generated
            guided.setProperty('validationUrl',generated['validation'])
            guided.setProperty('testUrl',generated['test'])
            QTest.qWait(100)
            consent=get('localCustodyConsent')
            assert not consent.property('checked')
            assert not get('sealDataset').property('enabled'), 'Local custody requires explicit consent'
            consent.setProperty('checked',True)
            QTest.qWait(100)
            assert guided.property('keysReady'), 'Consented local keys must be ready'
            click('sealDataset')
            assert root.property('activeVault'),variant(guided.property('outcome'))
            bridge.navigate('Data Analysis')
            QTest.qWait(150)
            assert get('workbenchAction').property('currentText').startswith('sealed_')
            if routes_only:
                from xtrust.domain.data_intelligence import MODULES_V22
                from xtrust.domain.engine_inventory import METHODS,ALL_METHODS
                actual=[]
                for gi,group in enumerate(m for m in MODULES_V22 if m.workspace=='Scientific Data Analysis'):
                    get('workbenchModulePicker').setProperty('currentIndex',gi)
                    QTest.qWait(75)
                    for ti,tab in enumerate(group.tabs):
                        if tab not in METHODS: continue
                        get('workbenchTabPicker').setProperty('currentIndex',ti)
                        QTest.qWait(75)
                        for mi,method in enumerate(METHODS[tab]):
                            get('workbenchAction').setProperty('currentIndex',mi)
                            QTest.qWait(75)
                            assert get('workbenchAction').property('currentText')=='sealed_'+method
                            for name,val in {'range_audit':{'lower':'0','upper':'100'},'seasonality':{'period':'5'}}.get(method,{}).items():
                                get('analysisOption_'+name).setProperty('text',val)
                            click('guidedRunAnalysis')
                            panel=get('analysisPanel')
                            def done():
                                o=variant(panel.property('outcome'))
                                return o.get('status') in ('FAILED','REJECTED','CANCELLED','BLOCKED') or (o.get('status')=='COMPLETED' and (o.get('result') or {}).get('payload') is not None)
                            wait_for(done)
                            outcome=variant(panel.property('outcome'))
                            assert outcome.get('status')=='COMPLETED', (method,outcome)
                            receipt=outcome['result']
                            assert receipt['payload']['method']==method and receipt['payload']['scope']=='TRAIN_CAPSULE_INTERNAL'
                            assert digest(__import__('xtrust.domain.artifacts',fromlist=['canonical_json']).canonical_json(receipt['payload'])) == receipt['sha256']
                            actual.append(method); print('PASS',method,flush=True)
                assert set(actual)==ALL_METHODS and len(actual)==47
                print('HF02 QML 47/47 route execution PASS',flush=True)
                return
            # Actual user action signal starts the registered scientific worker.
            click('guidedRunAnalysis')
            panel=get('analysisPanel')
            def guided_done():
                outcome = variant(panel.property('outcome'))
                assert outcome.get('status') not in ('FAILED','REJECTED','CANCELLED','BLOCKED'), outcome
                return outcome.get('status') == 'COMPLETED' and (outcome.get('result') or {}).get('payload') is not None
            try:
                wait_for(guided_done)
            except AssertionError as exc:
                raise AssertionError(('Guided analysis did not complete', variant(panel.property('outcome')), panel.property('analysisJob'))) from exc
            get('workbenchModulePicker').setProperty('currentIndex',2)
            QTest.qWait(100)
            get('workbenchTabPicker').setProperty('currentIndex',0)
            QTest.qWait(100)
            assert get('workbenchAction').property('currentText')=='sealed_summary'
            click('batchPreviewButton')
            click('batchRunButton')
            wait_for(lambda:not variant(panel.property('batchRun')).get('running'))
            rows=variant(panel.property('batchRun'))['rows']
            assert len(rows)==3 and all(r['status']=='COMPLETED' for r in rows), rows
            bridge.navigate('Preprocessing')
            QTest.qWait(120)
            click('preprocessDraft')
            prep=get('preprocessPanel')
            assert variant(prep.property('draft'))['status']=='READY',variant(prep.property('draft'))
            get('preregConfirm').setProperty('checked',True)
            click('preprocessRegister')
            assert variant(prep.property('registration'))['status']=='COMPLETED'
            click('preprocessRunCV')
            wait_for(lambda:bool(variant(prep.property('report')).get('payload')))
            assert variant(prep.property('report'))['payload']['g03']=='DRAFT_NOT_APPROVED'
            # A presentation mode change must not fork the project revision with sealed evidence.
            revision=project.revision; vault=root.property('activeVault')
            picker=get('workingModePicker')
            picker.setProperty('currentIndex',2); picker.activated.emit(2); QTest.qWait(120)
            assert bridge.mode=='Expert' and project.revision==revision and root.property('activeVault')==vault
            picker.setProperty('currentIndex',1); picker.activated.emit(1); QTest.qWait(120)
            assert bridge.mode=='Smart Guided' and project.revision==revision and root.property('activeVault')==vault
            # Native offscreen layout at standard and compact widths; check both themes.
            for size in ((1380,820),(1000,700),(740,560)):
                root.setProperty('width',size[0]);root.setProperty('height',size[1])
                for dark in (True,False):
                    root.setProperty('dark',dark);QTest.qWait(100)
                    image=root.grabWindow()
                    assert not image.isNull()
                    if os.environ.get('XTRUST_TEST_SCREENSHOT_DIR'):
                        image.save(str(Path(os.environ['XTRUST_TEST_SCREENSHOT_DIR'])/f'preprocessing_{size[0]}_{"dark" if dark else "light"}.png'))
            assert not [e for e in errors if 'TypeError:' in e or 'ReferenceError:' in e or 'Unable to assign' in e], errors
            # Close project: no stale scientific data or draft remains.
            project.closeProject();QTest.qWait(100)
            assert not root.property('activeVault')
            assert not variant(prep.property('report')).get('payload')
            print('HF02 QML guided workflow PASS')
        finally:
            scientific.workbench.close();jobs.close();root.close()


if __name__=='__main__' and ('--qml-probe' in sys.argv or '--routes-probe' in sys.argv):
    qml_probe('--routes-probe' in sys.argv)
