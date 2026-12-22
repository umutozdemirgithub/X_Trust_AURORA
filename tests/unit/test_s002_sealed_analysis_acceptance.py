"""Exercise every advertised sealed analysis through the public workbench."""
import json
import tempfile
import unittest
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from xtrust.application.project_workbench import ProjectWorkbench
from xtrust.infrastructure.projects import Projects
from xtrust.domain.artifacts import digest
from xtrust.domain.engine_inventory import METHODS
from xtrust.application.verified_exports import verified_view, table_text

class SealedAnalysisAcceptance(unittest.TestCase):
    def check_route(self, selected_tab, selected_method):
        with tempfile.TemporaryDirectory() as tmp:
            projects = Projects(Path(tmp)/'p.db')
            project = projects.create('Analysis acceptance')
            wb = ProjectWorkbench(trusted_local=True)
            def run(tab, action, **args):
                return wb.execute(projects, project['project'], project['revision'], tab, action, json.dumps(args))
            def pem():
                return rsa.generate_private_key(public_exponent=65537,key_size=3072).public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
            try:
                p=Path(tmp)/'data.csv'
                p.write_text('x,z,text,y,t\n'+''.join(f'{i+1},{(i*i)%31+1},word{i%7},{i%2},{i}\n' for i in range(100)))
                vault=run('Local & File Upload','import_sealed_csv',path=str(p),sha256=digest(p.read_bytes()),roles=['feature','feature','feature','target','time'],kinds=['integer','integer','text','integer','integer'],method='temporal',validation_public_pem=pem(),test_public_pem=pem())['vault']
                multi={'embedding_shift','isolation_forest','lof','pearson','spearman','kendall','histogram_mi','vif','pca','tsne','silhouette'}
                for tab, methods in METHODS.items():
                    for method in methods:
                        if (tab, method) != (selected_tab, selected_method):
                            continue
                        with self.subTest(tab=tab,method=method):
                            cols=['x','z'] if method in multi else ['x']
                            if method in {'fuzzy_duplicates','format_audit','text_profile'}: cols=['text']
                            if method in {'feature_target','separability','label_conflicts','target_copy'}: cols=['x','y']
                            if method=='class_balance': cols=['y']
                            if method=='temporal_gaps': cols=['t']
                            options={'period':4} if method=='seasonality' else {}
                            if method=='range_audit': options={'lower':0,'upper':100}
                            job=run(tab,'sealed_'+method,vault=vault,columns=cols,options=options)['job']
                            result=wb._core._queue().wait(job,60)
                            self.assertEqual(result['state'],'COMPLETED',str(result))
                            self.assertEqual(result['result']['payload']['method'],method)
                            self.assertEqual(result['result']['payload']['scope'],'TRAIN_CAPSULE_INTERNAL')
                            view=verified_view(result['result'])
                            self.assertEqual(view['method'],method)
                            self.assertTrue(view['rows'])
                            self.assertIn(view['plot_status'], ('AVAILABLE','TABLE_ONLY'))
                            self.assertTrue(table_text(result['result']))
            finally:
                wb.close()


def _route_test(tab, method):
    def test(self):
        self.check_route(tab, method)
    return test

for _tab, _methods in METHODS.items():
    for _method in _methods:
        setattr(SealedAnalysisAcceptance, 'test_route_' + _method, _route_test(_tab, _method))
