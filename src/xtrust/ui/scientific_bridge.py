"""Qt adapter for fixed synthetic demonstration, not production authorization."""
from PySide6.QtCore import QObject, Slot, Property, Signal, QUrl
from xtrust.application.synthetic_preview import demo, advisor_preview, overview_preview


class ScientificBridge(QObject):
    def __init__(self, parent=None, project_bridge=None):
        super().__init__(parent)
        self.project_bridge = project_bridge
        from xtrust.application.project_workbench import ProjectWorkbench
        import os
        self.workbench=ProjectWorkbench(trusted_local=os.environ.get("XTRUST_TRUSTED_LOCAL_RESEARCH") == "1")

    profileChanged = Signal()

    @Property(bool, notify=profileChanged)
    def trustedLocal(self):
        return self.workbench.trusted_local

    @Slot(bool)
    def setTrustedLocal(self, enabled):
        self.workbench.close()
        self.workbench.trusted_local = enabled is True
        self.profileChanged.emit()

    @Slot(QUrl, bool, result='QVariantMap')
    def createLocalKeys(self, directory, confirmed):
        if not self.trustedLocal or not directory.isLocalFile() or confirmed is not True:
            return {'status': 'BLOCKED'}
        try:
            from xtrust.application.guided_import import create_local_custodian_keys
            result = create_local_custodian_keys(directory.toLocalFile())
            return {'status': 'READY', 'validation': QUrl.fromLocalFile(result['validation']),
                    'test': QUrl.fromLocalFile(result['test']), 'directory': result['directory']}
        except (ValueError, OSError, RuntimeError):
            return {'status': 'REJECTED', 'message': 'Unable to create keys in selected folder.'}

    @Slot(QUrl, str, str, result='QVariantMap')
    def inspectCsv(self, url, delimiter, sheet):
        if not self.trustedLocal or not url.isLocalFile():
            return {'status': 'BLOCKED'}
        try:
            from xtrust.application.guided_import import inspect_csv
            return {'status': 'READY', **inspect_csv(url.toLocalFile(), delimiter, sheet)}
        except (ValueError, OSError, UnicodeError, RuntimeError):
            return {'status': 'REJECTED', 'message': 'Invalid dataset, worksheet or unavailable backend.'}

    @Slot(QUrl, str, str, str, QUrl, QUrl, str, str, str, int, int, int, result='QVariantMap')
    def guidedImport(self, url, sha, roles, kinds, validation, test, delimiter, sheet, method, validation_pct, test_pct, seed):
        if not self.trustedLocal or not all(u.isLocalFile() for u in (url, validation, test)):
            return {'status': 'BLOCKED'}
        if not self.project_bridge.loaded:
            return {'status': 'REJECTED', 'message': 'Create or open a project first.'}
        try:
            import json
            from xtrust.application.guided_import import import_parameters
            args = import_parameters(url.toLocalFile(), sha, json.loads(roles), json.loads(kinds),
                                     validation.toLocalFile(), test.toLocalFile(), delimiter, method=method, validation=validation_pct/100, test=test_pct/100, seed=seed, sheet=sheet)
            return self.workbenchExecute('Local & File Upload', 'import_sealed_csv', json.dumps(args))
        except (ValueError, OSError, UnicodeError, RuntimeError):
            return {'status': 'REJECTED', 'message': 'Check dataset configuration and public key files.'}

    @Slot(str, result='QVariantMap')
    def trainPreview(self, vault):
        if not self.trustedLocal or not self.project_bridge.loaded:
            return {'status': 'BLOCKED'}
        try:
            current = self.project_bridge.current
            return {'status': 'READY', **self.workbench.train_preview(
                self.project_bridge.service, current['project'], current['revision'], vault)}
        except (ValueError, PermissionError, KeyError, OSError, RuntimeError):
            return {'status': 'REJECTED'}

    @Slot(str, str, 'QVariantList', result='QVariantList')
    def batchPlan(self, tab, vault, columns):
        from xtrust.application.analysis_batch import plan_batch
        try:
            return plan_batch(self.workbenchStatus(tab)['routes'], vault, columns)
        except (ValueError, TypeError):
            return []

    @Slot(str, str, 'QVariantList', result='QVariantMap')
    def startBatch(self, tab, vault, columns):
        import json
        from xtrust.application.batch_runner import BatchRunner
        if getattr(self, '_batch', None) and self._batch.running:
            return self._batch.snapshot()
        self._batch_context = (self.project_bridge.current.get('project'), self.project_bridge.current.get('revision'))
        self._batch = BatchRunner(lambda t, a, p: self.workbenchExecute(t, a, json.dumps(p)), self.analysisStatus)
        return self._batch.start(tab, self.batchPlan(tab, vault, columns))

    @Slot(result='QVariantMap')
    def pollBatch(self):
        current = self.project_bridge.current
        if not self.trustedLocal or (current.get('project'), current.get('revision')) != self._batch_context:
            self._batch = None
            return {'running': False, 'rows': []}
        return self._batch.tick() if self._batch else {'running': False, 'rows': []}

    @Slot(str, result='QVariantList')
    def analysisFields(self, action):
        from xtrust.application.guided_analysis import fields
        return fields(action)

    @Slot(str, str, str, 'QVariantList', 'QVariantMap', result='QVariantMap')
    def guidedAnalysis(self, tab, action, vault, columns, values):
        import json
        from xtrust.application.guided_analysis import parameters
        try:
            args = parameters(action, vault, columns, values)
            return self.workbenchExecute(tab, action, json.dumps(args))
        except (ValueError, TypeError, OverflowError):
            return {'status':'REJECTED','message':'Select columns and enter valid numeric parameters.'}

    @Slot('QVariantMap', result='QVariantMap')
    def analysisPresentation(self, receipt):
        from xtrust.application.analysis_presentation import presentation
        try:
            return presentation(receipt)
        except (ValueError, TypeError, KeyError, OverflowError):
            return {}

    @Slot(QUrl, 'QVariantMap', result=bool)
    def exportAnalysis(self, url, receipt):
        from xtrust.application.analysis_presentation import presentation
        from xtrust.domain.artifacts import canonical_json
        try:
            if not self.trustedLocal or not url.isLocalFile(): return False
            presentation(receipt)
            with open(url.toLocalFile(), 'xb') as stream:
                stream.write(canonical_json(receipt))
            return True
        except (ValueError, TypeError, KeyError, OSError, OverflowError):
            return False

    @Slot(QUrl, 'QVariantMap', str, result=bool)
    def exportVerified(self, url, receipt, fmt):
        """Only verified, train-only receipts; never overwrite existing files."""
        if not self.trustedLocal or not url.isLocalFile():
            return False
        try:
            from xtrust.application.verified_exports import save_new
            save_new(url.toLocalFile(), receipt, fmt)
            return True
        except (ValueError, TypeError, KeyError, OSError, OverflowError, ImportError, RuntimeError):
            return False

    @Slot('QVariantMap', result=str)
    def verifiedCsv(self, receipt):
        if not self.trustedLocal:
            return ''
        try:
            from xtrust.application.verified_exports import table_text
            return table_text(receipt)
        except (ValueError, TypeError, KeyError, OSError, OverflowError):
            return ''

    @Slot('QVariantMap', result=bool)
    def copyVerifiedTable(self, receipt):
        if not self.trustedLocal:
            return False
        try:
            from xtrust.application.verified_exports import table_text
            from PySide6.QtGui import QGuiApplication
            clipboard = QGuiApplication.clipboard()
            if clipboard is None:
                return False
            clipboard.setText(table_text(receipt))
            return True
        except (ValueError, TypeError, KeyError, OSError, OverflowError, RuntimeError):
            return False

    @Slot(str, result='QVariantMap')
    def analysisStatus(self, job):
        import json
        return self.workbenchExecute('Compute & Memory Profiling', 'queue_status', json.dumps({'job':job}))

    @Slot(str, result='QVariantMap')
    def workbenchStatus(self, tab):
        from xtrust.domain.workbench_catalog import tab_status
        try:
            info=tab_status(tab, trusted_local=self.workbench.trusted_local)
            info['execution_enabled']=any(r['execution_status'] in ('TRUSTED_LOCAL_AVAILABLE','DIAGNOSTIC_AVAILABLE') for r in info['routes'])
            if any(r['execution_status']=='TRUSTED_LOCAL_AVAILABLE' for r in info['routes']):
                info['status']='TRUSTED_LOCAL_PARTIAL'
                info['note']='Trusted local research only; no OS isolation qualification; final evaluation requires explicit approval and external custodian key.'
            return info
        except ValueError:
            return {'routes': [], 'status': 'NOT_ROUTED', 'note': 'Select a tab'}

    @Slot(str, str, str, result='QVariantMap')
    def workbenchExecute(self, tab, action, parameters):
        from xtrust.application.execution_policy import ExecutionPolicy, Operation
        # Do not read project, parse parameters or touch a file before authorization.
        try:
            from xtrust.application.execution_policy import authorize_local_route
            authorize_local_route(tab, action, trusted_local=self.workbench.trusted_local)
            current = self.project_bridge.current
            result = self.workbench.execute(self.project_bridge.service,
                current['project'], current['revision'], tab, action, parameters)
            return {'status':'COMPLETED', 'result':result}
        except PermissionError:
            return {'status':'BLOCKED', 'message':'Route unavailable under current research access profile.'}
        except (ValueError, KeyError, TypeError, OSError,RuntimeError,OverflowError):
            return {'status':'REJECTED', 'message':'Invalid or unavailable project operation.'}

    @Slot(str, result='QVariantMap')
    def preview(self, view):
        try:
            return demo(view)
        except ValueError:
            return {}

    @Slot(str, result='QVariantMap')
    def advisor(self, view):
        try:
            return advisor_preview(view)
        except ValueError:
            return {}

    @Slot(result='QVariantMap')
    def overview(self):
        return overview_preview()

    @Slot(str, result='QVariantMap')
    def advancedPreview(self, method):
        from xtrust.domain.consolidated_science import synthetic_preview
        try:
            return synthetic_preview(method)
        except (ValueError, ImportError) as exc:
            return {'result': 'Unavailable', 'note': str(exc)}

    @Slot(str, str, str, result='QVariantMap')
    def closureAdvice(self, module, tab, mode):
        from xtrust.domain.closure_advisor import advise
        try:
            result = advise(module, tab, mode)
            return {key: list(value) if isinstance(value, tuple) else value
                    for key, value in result.items()}
        except ValueError:
            return {}

    @Slot(str, result='QVariantList')
    def internalMethods(self, tab):
        from xtrust.domain.engine_inventory import METHODS
        return list(METHODS.get(tab, ()))

    @Slot(str, result='QVariantList')
    def componentMethods(self, tab):
        from xtrust.domain.component_inventory import component_inventory
        return [c for r in component_inventory() if r['tab']==tab for c in r['components']]
