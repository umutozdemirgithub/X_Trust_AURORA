import json
import sqlite3
from pathlib import Path
from xtrust.application.project_workbench import ProjectWorkbench
from xtrust.infrastructure.projects import Projects
from xtrust.domain.artifacts import digest


def test_public_staging_and_scope(tmp_path):
    projects=Projects(tmp_path/'p.db'); p=projects.create('Staging')
    wb=ProjectWorkbench(trusted_local=True)
    def run(tab,action,**args):
        return wb.execute(projects,p['project'],p['revision'],tab,action,json.dumps(args))
    try:
        f=tmp_path/'source.jsonl'; f.write_text('{"x":1,"email":"a@example.com"}\n{"x":2,"email":"b@example.com"}\n')
        key=run('Streaming & API Ingestion','import_jsonl',path=str(f),columns=['x','email'])['dataset']
        masked=run('Anonymization & Masking','mask',dataset=key,columns=['email'])['dataset']
        assert masked!=key
        assert run('Downstream Impact Map','downstream',dataset=key)['reachable']==[masked]
        assert run('Diff & Delta Comparison','compare',dataset=key,other=masked)['added_rows']==2
        assert run('Domain Tags & Semantic Search','search_attached',query='email')
        ref=run('Git-like Branching & Tagging','reference_move',dataset=key,name='main')
        assert run('Time-Travel & Rollback','reference_move',dataset=masked,name='main',expected_event=ref['event'])['dataset']==masked
        db=tmp_path/'input.db'
        with sqlite3.connect(db) as conn:
            conn.execute('create table sample(x integer)');conn.execute('insert into sample values (1)')
        assert run('Database & Data Warehouse','import_sqlite',path=str(db),table='sample')['rows']==1
        csv=tmp_path/'source.csv';csv.write_text('x,y\n1,2\n3,4\n')
        assert run('Cloud & Object Storage','import_object',path=str(csv),format='csv',sha256=digest(csv.read_bytes()))['rows']==2
        import pytest
        with pytest.raises(PermissionError): run('PII & Sensitive Data Detection','privacy',dataset='0'*64)
        other=projects.create('Other')
        with pytest.raises(PermissionError): wb.execute(projects,other['project'],other['revision'],'PII & Sensitive Data Detection','privacy',json.dumps({'dataset':key}))
    finally: wb.close()


def test_public_proxy_association(tmp_path):
    import pytest
    from xtrust.application.project_workbench import _ProjectWorkbenchCore
    from xtrust.domain.dataset import Dataset, Role
    from xtrust.domain.schema import Kind
    from xtrust.application.execution_policy import SEALED_LOCAL_ROUTES
    from xtrust.domain.data_intelligence import MODULES_V22
    projects=Projects(tmp_path/'proxy.db'); p=projects.create('Proxy')
    core=_ProjectWorkbenchCore(projects,p['project'],p['revision'])
    wb=ProjectWorkbench(trusted_local=True)
    tab='Protected Attribute & Proxy Bias'
    try:
        d=Dataset(('feature','label','time','protected'),tuple((str(i%2),i%3,i,str((i//2)%2)) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
        binding=core.prepare(core._attach(d),(Kind.TEXT,Kind.INTEGER,Kind.INTEGER,Kind.TEXT),'classification','temporal')['binding']
        def run(**kw):
            return wb.execute(projects,p['project'],p['revision'],tab,'proxy_association',json.dumps(dict(binding=binding,**kw)))
        result=run(protected='protected',feature='feature')
        assert result['payload']['n']==72
        assert result['payload']['value']==pytest.approx(0)
        assert result['sha256']==digest(__import__('xtrust.domain.artifacts',fromlist=['canonical_json']).canonical_json(result['payload']))
        with pytest.raises(PermissionError): run(protected='feature',feature='protected')
        with pytest.raises(ValueError): run(protected='protected',feature='feature',min_group=30)
        assert {t for t,a in SEALED_LOCAL_ROUTES}=={t for m in MODULES_V22 for t in m.tabs}
    finally:
        wb.close();core.close()
