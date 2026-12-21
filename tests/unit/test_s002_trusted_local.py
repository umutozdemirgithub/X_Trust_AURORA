import json
import tempfile
import unittest
from pathlib import Path
from xtrust.application.project_workbench import ProjectWorkbench
from xtrust.application.execution_policy import authorize_local_route, SEALED_LOCAL_ROUTES
from xtrust.infrastructure.projects import Projects
from xtrust.domain.artifacts import digest
from xtrust.domain.workbench_catalog import actions

class TrustedLocalTests(unittest.TestCase):
    def test_allowlist_exact_and_default_closed(self):
        for tab, action in SEALED_LOCAL_ROUTES:
            self.assertIn(action, [r['action'] for r in actions(tab)])
            with self.assertRaises(PermissionError): authorize_local_route(tab, action)
            authorize_local_route(tab, action, trusted_local=True)
        for tab, action in [('Local & File Upload','import_file'),('Holdout Vault','seal_vault'),('Ingestion & Validation Queue','sealed_cv_submit'),('Holdout Vault','queue_sealed')]:
            with self.assertRaises(PermissionError): authorize_local_route(tab, action, trusted_local=True)

    def test_public_sealed_workflow(self):
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
        with tempfile.TemporaryDirectory() as tmp:
            projects=Projects(Path(tmp)/'p.db'); project=projects.create('Local research')
            wb=ProjectWorkbench(trusted_local=True)
            try:
                def run(tab,action,**a):
                    return wb.execute(projects,project['project'],project['revision'],tab,action,json.dumps(a))
                def pem(key):
                    return key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
                validation_key = rsa.generate_private_key(public_exponent=65537,key_size=3072)
                test_key = rsa.generate_private_key(public_exponent=65537,key_size=3072)
                p=Path(tmp)/'data.csv';p.write_text('x,y,t\n'+''.join(f'{i},{2*i},{i}\n' for i in range(60)))
                vault=run('Local & File Upload','import_sealed_csv',path=str(p),sha256=digest(p.read_bytes()),roles=['feature','target','time'],kinds=['integer']*3,method='temporal',validation_public_pem=pem(validation_key),test_public_pem=pem(test_key))
                self.assertFalse(vault['full_snapshot_persisted'])
                self.assertEqual(run('Access Control & Encryption','vault_audit',vault=vault['vault']),vault)
                from xtrust.domain.workbench_catalog import SEALED_HUB_VIEWS
                for tab, action in SEALED_HUB_VIEWS.items():
                    with self.subTest(view=action):
                        view=run(tab,action,vault=vault['vault'])
                        self.assertEqual(view['train_rows'],36)
                        self.assertFalse(view['authorization'])
                        self.assertNotIn('rows',view)
                self.assertEqual(run('Holdout Vault','sealed_partition_status',vault=vault['vault'])['release'],'BLOCKED')
                analysis=run('Robust Summary Statistics','sealed_summary',vault=vault['vault'],columns=['x'])
                result=wb._core._queue().wait(analysis['job'],60)
                self.assertEqual(result['state'],'COMPLETED')
                self.assertEqual(result['result']['payload']['result']['median'],17.5)
                with self.assertRaises(PermissionError):
                    run('Robust Summary Statistics','sealed_pca',vault=vault['vault'],columns=['x'])
                draft=run('Artifact & Run Binding','sealed_protocol_draft',vault=vault['vault'],problem='regression',method='walk_forward',folds=3,metrics=['mae'])
                reg=run('Artifact & Run Binding','sealed_cv_register',protocol=draft['protocol'],models=['dummy','ridge'],primary_metric='mae')
                job=run('Ingestion & Validation Queue','sealed_cv_run_registered',registration=reg['registration'])['job']
                self.assertEqual(wb._core._queue().wait(job,60)['state'],'COMPLETED')
                status=run('Compute & Memory Profiling','queue_status',job=job)
                self.assertEqual(status['state'],'COMPLETED')
                self.assertIsNotNone(status['profile'])
                events=run('Real-Time Event Log Stream','queue_events')
                self.assertGreater(events['cursor'],0)
                self.assertEqual(run('Real-Time Event Log Stream','queue_events',cursor=events['cursor'])['events'],[])
                saved=run('Ingestion & Validation Queue','sealed_cv_collect',job=job)
                report=run('Smart Advisor Health Checks','sealed_cv_registered_report',artifact=saved['artifact'])
                self.assertEqual(report['payload']['g04_g07'],'LOCKED')
                self.assertEqual(report['payload']['primary_metric'],'mae')
                self.assertEqual(run('Smart Advisor Health Checks','sealed_cv_advice',artifact=saved['artifact']),report['payload']['advisor'])
                with self.assertRaises(PermissionError):
                    run('Smart Advisor Health Checks','sealed_cv_advice',artifact='0'*64)
                review=run('Artifact & Run Binding','sealed_gate_review',vault=vault['vault'],registration=reg['registration'],artifact=saved['artifact'])['payload']
                self.assertEqual([g['status'] for g in review['gates']], ['EVIDENCE_VERIFIED','EVIDENCE_VERIFIED','DRAFT_VERIFIED']+['LOCKED']*4)
                self.assertEqual(review['approved_prefix'],0)
                self.assertEqual(review['holdout_release'],'BLOCKED')
                with self.assertRaises(ValueError):
                    run('Artifact & Run Binding','sealed_gate_review',vault=vault['vault'],artifact=saved['artifact'])
                ranking=run('Artifact & Run Binding','sealed_candidate_review',artifact=saved['artifact'])['payload']
                self.assertEqual(ranking['leading_candidates'],['ridge'])
                self.assertIsNone(ranking['champion'])
                self.assertEqual(ranking['holdout_release'],'BLOCKED')
                self.assertLess(ranking['ranking'][0]['mean'],ranking['ranking'][1]['mean'])
                with self.assertRaises(ValueError):
                    run('Artifact & Run Binding','sealed_selection_record',artifact=saved['artifact'],model='dummy')
                selection=run('Artifact & Run Binding','sealed_selection_record',artifact=saved['artifact'],model='ridge')
                lock=run('Artifact & Run Binding','sealed_lock_draft',selection=selection['selection'])
                self.assertEqual(lock['model'],'ridge')
                self.assertEqual(lock['holdout_release'],'BLOCKED')
                self.assertEqual(lock['status'],'LOCK_DRAFT_NOT_APPROVED')
                self.assertEqual(lock,run('Artifact & Run Binding','sealed_lock_draft',selection=selection['selection']))
                checked=run('Artifact & Run Binding','sealed_lock_review',lock_draft=lock['lock_draft'])
                self.assertEqual(checked['payload']['holdout_release'],'BLOCKED')
                self.assertEqual(checked['payload']['model'],'ridge')
                for confirmation, sha, error in [(False, checked['sha256'], ValueError), (True, '0'*64, PermissionError)]:
                    with self.assertRaises(error):
                        run('Artifact & Run Binding','sealed_approve_prefix',lock_draft=lock['lock_draft'],review_sha256=sha,confirm=confirmation)
                approval=run('Artifact & Run Binding','sealed_approve_prefix',lock_draft=lock['lock_draft'],review_sha256=checked['sha256'],confirm=True)
                self.assertEqual(approval['approved_prefix'],5)
                self.assertEqual(approval['holdout_release'],'BLOCKED')
                self.assertEqual([r['gate'] for r in approval['records']],list(range(1,6)))
                self.assertEqual(approval,run('Artifact & Run Binding','sealed_approve_prefix',lock_draft=lock['lock_draft'],review_sha256=checked['sha256'],confirm=True))
                with self.assertRaises(PermissionError):
                    wb._core._sealed_final_evaluate(approval['approval'], validation_key, True)
                key_path = Path(tmp)/'test.pem'
                key_path.write_bytes(test_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
                with self.assertRaises(ValueError):
                    run('Artifact & Run Binding','sealed_final_evaluate',approval=approval['approval'],key_path=str(key_path),confirm=False)
                final = run('Artifact & Run Binding','sealed_final_evaluate',approval=approval['approval'],key_path=str(key_path),confirm=True)
                self.assertEqual(final['payload']['model'], 'ridge')
                self.assertEqual(final['payload']['test_rows'], 12)
                with self.assertRaises(PermissionError):
                    run('Artifact & Run Binding','sealed_final_evaluate',approval=approval['approval'],key_path=str(key_path),confirm=True)
                archive = run('Artifact & Run Binding','sealed_archive',artifact=final['artifact'])
                self.assertEqual(archive, wb._core._sealed_archive(final['artifact']))
                other=projects.create('Other')
                with self.assertRaises(PermissionError):
                    wb.execute(projects,other['project'],other['revision'],'Artifact & Run Binding','sealed_candidate_review',json.dumps({'artifact':saved['artifact']}))
                with self.assertRaises(PermissionError): wb.execute(projects,other['project'],other['revision'],'Access Control & Encryption','vault_audit',json.dumps({'vault':vault['vault']}))
            finally: wb.close()

    def test_profile_inventory_matches_authorization(self):
        for enabled in (False, True):
            wb=ProjectWorkbench(trusted_local=enabled)
            report=wb.execute(None,None,None,'Smart Advisor Health Checks','advisor_health','{}')
            self.assertEqual(report['trusted_local_routes'],len(SEALED_LOCAL_ROUTES)-1 if enabled else 0)
            self.assertEqual(report['blocked_routes']+report['trusted_local_routes']+1,sum(len(t['routes']) for t in report['route_inventory']))
            self.assertIsNone(wb._core)
