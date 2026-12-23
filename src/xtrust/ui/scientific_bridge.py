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
        self._batch = None
        self._batch_context = None
        self._scope = self._context()
        if project_bridge is not None:
            project_bridge.changed.connect(self._project_changed)

    def _context(self):
        current = self.project_bridge.current if self.project_bridge is not None else {}
        return current.get('project'), current.get('revision')

    def _project_changed(self):
        scope = self._context()
        if scope != self._scope:
            self.workbench.close()
            self._batch = None
            self._scope = scope

    def _project_args(self):
        if not self.trustedLocal or self.project_bridge is None or not self.project_bridge.loaded:
            raise PermissionError('Trusted project required')
        return self.project_bridge.service, *self._context()


    profileChanged = Signal()

    @Property(bool, notify=profileChanged)
    def trustedLocal(self):
        return self.workbench.trusted_local

    @Slot(bool)
    def setTrustedLocal(self, enabled):
        self.workbench.close()
        self._batch = None
        self.workbench.trusted_local = enabled is True
        self.profileChanged.emit()

    @Slot(QUrl, str, str, bool, result='QVariantMap')
    def createProtectedKeys(self, directory, validation_password, test_password, confirmed):
        if not self.trustedLocal or not directory.isLocalFile() or confirmed is not True:
            return {'status': 'BLOCKED', 'message':'Enable trusted local research, confirm custody and select a local folder.'}
        try:
            from xtrust.application.custodian_keys import create_protected_keys
            result = create_protected_keys(directory.toLocalFile(), validation_password, test_password)
            return {'status':'READY','directory':result['directory'],'protection':result['protection'],
                    **{role:QUrl.fromLocalFile(result['keys'][role]['public']) for role in ('validation','test')}}
        except PermissionError:
            return {'status':'REJECTED','message':'Private storage permissions could not be verified. Choose a private local NTFS folder.'}
        except ValueError:
            return {'status':'REJECTED','message':'Check passphrase rules and select a regular local folder.'}
        except OSError:
            return {'status':'REJECTED','message':'Local storage operation failed. Check folder access and available space.'}
        except (RuntimeError, ImportError, KeyError):
            return {'status':'REJECTED','message':'Key generation or verification failed. Contact support; do not share passphrases.'}

    @Slot(QUrl, result='QVariantMap')
    def publicKeyInfo(self, url):
        if not self.trustedLocal or not url.isLocalFile():
            return {'status':'BLOCKED'}
        try:
            from xtrust.application.custodian_keys import public_key_info
            return {'status':'READY', **public_key_info(url.toLocalFile())}
        except (ValueError, OSError, RuntimeError, ImportError):
            return {'status':'REJECTED','message':'Select an RSA 3072–4096 public PEM file.'}

    @Slot(QUrl,QUrl,str,result='QVariantMap')
    def verifyCustodyPair(self, private, public, password):
        if not self.trustedLocal or not private.isLocalFile() or not public.isLocalFile():
            return {'status':'BLOCKED'}
        try:
            from xtrust.application.custodian_keys import verify_key_pair
            return verify_key_pair(private.toLocalFile(),public.toLocalFile(),password or None)
        except (ValueError, TypeError, OSError, RuntimeError, ImportError):
            return {'status':'REJECTED','message':'Key or passphrase mismatch. No holdout was opened.'}

    @Slot(result='QVariantList')
    def sealedVaults(self):
        try:
            return self.workbench.list_sealed(*self._project_args())
        except (ValueError, PermissionError, OSError, RuntimeError, KeyError):
            return []

    @Slot(result='QVariantList')
    def researchCatalog(self):
        from xtrust.domain.research_studio import catalog
        return catalog()

    @Slot(str, 'QVariantList', result='QVariantMap')
    def researchFields(self,method,schema):
        from xtrust.domain.research_studio import descriptor,eligible_columns
        try:
            d=descriptor(method)
            d['bindings']=[dict(b,columns=eligible_columns(b,schema)) for b in d['bindings']]
            return d
        except (ValueError,KeyError,TypeError):
            return {}

    def _research_call(self, operation, *args):
        try:
            return {'status':'READY',**operation(*self._project_args(),*args)}
        except PermissionError:
            return {'status':'BLOCKED','message':'Trusted local, current project and sealed training scope required.'}
        except (ValueError, TypeError, KeyError, OSError, RuntimeError, ImportError, OverflowError):
            return {'status':'REJECTED','message':'Invalid bindings, parameters, provenance or unavailable research operation.'}

    @Slot(str,str,'QVariantMap','QVariantMap',result='QVariantMap')
    def researchSubmit(self,vault,method,bindings,parameters):
        return self._research_call(self.workbench.research_submit,vault,
            dict(method=method,bindings=bindings,parameters=parameters))

    @Slot(str,result='QVariantMap')
    def researchStatus(self,job):
        return self._research_call(self.workbench.research_status,job)

    @Slot(str,result='QVariantMap')
    def researchCancel(self,job):
        return self._research_call(self.workbench.research_cancel,job)

    @Slot(str,'QVariantList',str,float,result='QVariantMap')
    def researchAdjust(self,vault,artifacts,method,alpha):
        return self._research_call(self.workbench.research_adjust,vault,artifacts,method,alpha)

    @Slot(str,result='QVariantMap')
    def researchRead(self,artifact):
        return self._research_call(self.workbench.research_read,artifact)

    @Slot(str,result='QVariantList')
    def researchHistory(self,vault):
        try:
            return self.workbench.research_history(*self._project_args(),vault)
        except (PermissionError,ValueError,KeyError,OSError,RuntimeError):
            return []

    @Slot(str,'QVariantMap',result='QVariantMap')
    def researchDesign(self,method,parameters):
        from xtrust.domain.research_studio import prospective
        try:
            return {'status':'READY',**prospective(method,parameters)}
        except (ValueError,TypeError,OverflowError,ArithmeticError):
            return {'status':'REJECTED','message':'Invalid prospective design parameters.'}

    @Slot(QUrl,str,result=bool)
    def researchExport(self,url,artifact):
        from xtrust.domain.artifacts import canonical_json
        try:
            if not url.isLocalFile(): return False
            proof=self.workbench.research_read(*self._project_args(),artifact)
            with open(url.toLocalFile(),'xb') as stream:
                stream.write(canonical_json(proof))
            return True
        except (PermissionError,ValueError,TypeError,KeyError,OSError,RuntimeError):
            return False

    @Slot(str,result='QVariantMap')
    def preprocessingAudit(self,vault):
        try:
            return {'status':'READY',**self.workbench.preprocessing_audit(*self._project_args(),vault)}
        except (ValueError, PermissionError, OSError, RuntimeError, KeyError):
            return {'status':'REJECTED','message':'Select a verified sealed dataset for this project revision.'}

    @Slot(str,str,'QVariantMap',result='QVariantMap')
    def preprocessingPreview(self,vault,feature,policy):
        try:
            return {'status':'READY',**self.workbench.preprocessing_preview(*self._project_args(),vault,feature,policy)}
        except (ValueError, PermissionError, OSError, RuntimeError, KeyError, TypeError, ImportError):
            return {'status':'REJECTED','message':'Preview requires a verified numeric training feature and valid policy.'}

    @Slot(str, str, str, int, 'QVariantMap', result='QVariantMap')
    def studioPlan(self, vault, problem, method, gap, policy):
        """Read a verified train-only schema and validate an unfitted policy."""
        try:
            audit=self.preprocessingAudit(vault)
            if audit.get('status')!='READY': raise PermissionError('Unverified vault')
            from xtrust.domain.preprocessing_studio import validate_studio, advisor
            features=audit['features']
            plan=validate_studio(policy,feature_names=[f['name'] for f in features],
                numeric_features=[f['name'] for f in features if f['kind'] in ('integer','float')],
                problem=problem,split_method=audit['split_method'],cv_method=method,gap=gap)
            return {'status':'READY',**plan,'advisor':advisor(plan)}
        except (ValueError, PermissionError, OSError, RuntimeError, KeyError, TypeError, ImportError):
            return {'status':'REJECTED','message':'Studio policy rejected: check feature types, order, horizon, group and fold method.'}

    @Slot(str,str,str,int,'QVariantList',int,int,result='QVariantMap')
    @Slot(str,str,str,int,'QVariantList',int,int,'QVariantMap',result='QVariantMap')
    def preprocessingDraft(self,vault,problem,method,folds,metrics,seed,gap,preprocessing=None):
        try:
            return {'status':'READY',**self.workbench.preprocessing_draft(*self._project_args(),vault,
              problem=problem,method=method,folds=folds,metrics=metrics,seed=seed,gap=gap,preprocessing=preprocessing)}
        except (ValueError, PermissionError, OSError, RuntimeError, KeyError, TypeError, ImportError):
            return {'status':'REJECTED','message':'CV plan rejected: check target type, class/group support, duplicate features, fold size and temporal order.'}

    @Slot(str,QUrl,str,bool,result='QVariantMap')
    def protectedFinal(self,approval,url,password,confirmed):
        if not url.isLocalFile() or confirmed is not True:
            return {'status':'BLOCKED'}
        try:
            result = self.workbench.protected_final(*self._project_args(),approval,url.toLocalFile(),password or None,confirmed)
            return {'status':'COMPLETED','result':result}
        except (ValueError, PermissionError, TypeError, OSError, RuntimeError, KeyError, ImportError):
            return {'status':'REJECTED','message':'Approval, custody or final scoring rejected. A consumed test cannot be retried.'}

    @Slot(QUrl, str, str, result='QVariantMap')
    def inspectCsv(self, url, delimiter, sheet):
        if not self.trustedLocal or not url.isLocalFile():
            return {'status': 'BLOCKED'}
        try:
            from xtrust.application.guided_import import inspect_csv
            return {'status': 'READY', **inspect_csv(url.toLocalFile(), delimiter, sheet)}
        except (ValueError, OSError, UnicodeError, RuntimeError):
            return {'status': 'REJECTED', 'message': 'Invalid dataset, worksheet or unavailable backend.'}

    @Slot(QUrl, str, str, str, QUrl, QUrl, str, str, str, int, int, int, str, str, result='QVariantMap')
    def guidedImport(self, url, sha, roles, kinds, validation, test, delimiter, sheet, method, validation_pct, test_pct, seed, validation_fp, test_fp):
        if not self.trustedLocal or not all(u.isLocalFile() for u in (url, validation, test)):
            return {'status': 'BLOCKED'}
        if not self.project_bridge.loaded:
            return {'status': 'REJECTED', 'message': 'Create or open a project first.'}
        try:
            import json
            from xtrust.application.guided_import import import_parameters
            args = import_parameters(url.toLocalFile(), sha, json.loads(roles), json.loads(kinds),
                                     validation.toLocalFile(), test.toLocalFile(), delimiter, method=method, validation=validation_pct/100, test=test_pct/100, seed=seed, sheet=sheet)
            from xtrust.domain.vault_package import _key
            actual = (_key(args['validation_public_pem'])[1], _key(args['test_public_pem'])[1])
            if actual[0] == actual[1]:
                return {'status':'REJECTED','message':'Validation and test require different public keys.'}
            if actual != (validation_fp,test_fp):
                return {'status':'REJECTED','message':'A public key changed after selection. Re-select both public files.'}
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
            import json
            schema = self.workbenchExecute('Strict Schema Definition','sealed_schema',json.dumps({'vault':vault}))
            if schema.get('status') != 'COMPLETED':
                return []
            report = self.preprocessingAudit(vault)
            if report.get('status') != 'READY':
                return []
            return plan_batch(self.workbenchStatus(tab)['routes'], vault, columns,
                              schema=schema['result']['columns'], split_method=report['split_method'])
        except (ValueError, TypeError):
            return []

    @Slot(str, str, 'QVariantList', result='QVariantMap')
    def startBatch(self, tab, vault, columns):
        import json
        from xtrust.application.batch_runner import BatchRunner
        if not self.trustedLocal or not self.project_bridge.loaded:
            return {'running':False,'rows':[]}
        if self._batch and self._batch.running:
            return self._batch.snapshot()
        self._batch_context = (self.project_bridge.current.get('project'), self.project_bridge.current.get('revision'))
        self._batch = BatchRunner(lambda t, a, p: self.workbenchExecute(t, a, json.dumps(p)), self.analysisStatus)
        return self._batch.start(tab, self.batchPlan(tab, vault, columns))

    @Slot(result='QVariantMap')
    def pollBatch(self):
        if not self.trustedLocal or self._context() != self._batch_context:
            self._batch = None
            return {'running': False, 'rows': []}
        return self._batch.tick() if self._batch else {'running': False, 'rows': []}

    @Slot(result='QVariantMap')
    def stopBatch(self):
        return self._batch.stop_pending() if self._batch else {'running':False,'rows':[]}

    @Slot()
    def detachBatch(self):
        if self._batch:
            self._batch.stop_pending()
        self._batch = None

    @Slot(str,'QVariantList',result='QVariantMap')
    def suggestAnalysisColumns(self,action,schema):
        from xtrust.application.guided_analysis import suggest_columns
        try:
            return suggest_columns(action,schema)
        except (KeyError,TypeError,ValueError):
            return {'columns':[],'note':'Select a verified dataset.'}

    @Slot(str, result='QVariantList')
    def analysisFields(self, action):
        from xtrust.application.guided_analysis import fields
        return fields(action)

    @Slot(str, str, str, 'QVariantList', 'QVariantMap', result='QVariantMap')
    def guidedAnalysis(self, tab, action, vault, columns, values):
        import json
        from xtrust.application.guided_analysis import parameters
        try:
            from xtrust.application.execution_policy import authorize_local_route
            authorize_local_route(tab,action,trusted_local=self.trustedLocal)
            from xtrust.application.guided_analysis import order_columns
            schema = self.workbenchExecute('Strict Schema Definition','sealed_schema',json.dumps({'vault':vault}))
            if schema.get('status') != 'COMPLETED':
                return schema
            args = parameters(action, vault, order_columns(action,columns,schema['result']['columns']), values)
            return self.workbenchExecute(tab, action, json.dumps(args))
        except PermissionError:
            return {'status':'BLOCKED','message':'Research access unavailable.'}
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
    @Slot(QUrl, 'QVariantMap', str, int, result=bool)
    def exportVerified(self, url, receipt, fmt, dpi=300):
        """Only verified, train-only receipts; never overwrite existing files."""
        if not self.trustedLocal or not url.isLocalFile():
            return False
        try:
            from xtrust.application.verified_exports import save_new
            save_new(url.toLocalFile(), receipt, fmt, dpi=dpi)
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
