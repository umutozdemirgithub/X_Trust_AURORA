import pytest
from xtrust.domain.research_workflow import execute, capability_inventory, advise
from xtrust.domain.research_audit import ResearchJournal
from xtrust.domain.research_planner import plan, _hash
from tests.unit.test_s002_v3_capsule import real_capsule


def test_audited_real_run(real_capsule,tmp_path):
    raw,sha=real_capsule
    j=ResearchJournal(tmp_path/'audit.db')
    r=execute(j,raw,sha,plan('linear_regression',sha,{}),{'rows':['x'],'target':'y'})
    assert r['sha256']==_hash(r['output'])
    assert r['journal_anchor']==j.verify()
    assert not r['output']['receipt']['payload']['authorization']
    import sqlite3
    with sqlite3.connect(j.path) as db:
        records=db.execute('select payload from receipts order by seq').fetchall()
    assert len(records)==2 and 'coefficients' not in str(records) and 'private' not in str(records)


def test_failed_run(real_capsule,tmp_path):
    raw,sha=real_capsule
    j=ResearchJournal(tmp_path/'audit.db')
    with pytest.raises(PermissionError):
        execute(j,raw,sha,plan('association',sha,{},mode='confirmatory',hypothesis='H1'),{'x':'x','y':'y'})
    import sqlite3
    with sqlite3.connect(j.path) as db:
        assert 'failed' in db.execute('select payload from receipts order by seq desc').fetchone()[0]


def test_inventory():
    rows=capability_inventory()
    assert len(rows)>20 and any(r['training_binding'] for r in rows)
    assert not any(r['confirmatory'] for r in rows)


def test_advice():
    assert advise({'p_value':.01,'limitations':['Independent observations']})[0]['evidence']==.01
    assert advise({})==[]
