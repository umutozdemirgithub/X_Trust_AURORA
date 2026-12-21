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
