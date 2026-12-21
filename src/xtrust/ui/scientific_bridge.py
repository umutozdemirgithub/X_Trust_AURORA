"""Qt adapter for fixed synthetic demonstration, not production authorization."""
from PySide6.QtCore import QObject, Slot
from xtrust.application.synthetic_preview import demo, advisor_preview, overview_preview


class ScientificBridge(QObject):
    def __init__(self, parent=None, project_bridge=None):
        super().__init__(parent)
        self.project_bridge = project_bridge
        from xtrust.application.project_workbench import ProjectWorkbench
        import os
        self.workbench=ProjectWorkbench(trusted_local=os.environ.get("XTRUST_TRUSTED_LOCAL_RESEARCH") == "1")

    @Slot(str, result='QVariantMap')
    def workbenchStatus(self, tab):
        from xtrust.domain.workbench_catalog import tab_status
        try:
            info=tab_status(tab)
            from xtrust.application.execution_policy import SEALED_LOCAL_ROUTES
            for route in info['routes']:
                if self.workbench.trusted_local and (tab, route['action']) in SEALED_LOCAL_ROUTES:
                    route['execution_status']='TRUSTED_LOCAL_AVAILABLE'
            info['execution_enabled']=any(r['execution_status']=='TRUSTED_LOCAL_AVAILABLE' for r in info['routes'])
            if info['execution_enabled']:
                info['status']='TRUSTED_LOCAL_PARTIAL'
                info['note']='Trusted local research only; no OS isolation qualification or holdout release.'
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
