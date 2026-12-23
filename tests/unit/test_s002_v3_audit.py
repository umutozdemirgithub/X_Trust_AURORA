import sqlite3
import pytest
from xtrust.domain.research_audit import ResearchJournal
from xtrust.domain.research_planner import plan

def test_chain_and_tamper(tmp_path):
    path=tmp_path/'audit.db'; j=ResearchJournal(path)
    assert j.verify()=='0'*64
    j.append({'status':'started'}); last=j.append({'status':'completed'})
    assert ResearchJournal(path).verify()==last
    with sqlite3.connect(path) as db: db.execute("UPDATE receipts SET payload='{}' WHERE seq=1")
    with pytest.raises(ValueError): j.verify()
    with pytest.raises(ValueError): j.append({'status':'new'})

def test_failed_confirmatory_logged(tmp_path):
    path=tmp_path/'audit.db'; j=ResearchJournal(path)
    p=plan('nominal_krippendorff','a'*64,{},mode='confirmatory',hypothesis='H1')
    with pytest.raises(ValueError): j.run_synthetic(p,{'ratings':[['a','b']]})
    with sqlite3.connect(path) as db:
        rows=db.execute('SELECT payload FROM receipts ORDER BY seq').fetchall()
    assert len(rows)==2 and 'failed' in rows[1][0] and 'ratings' not in str(rows)

def test_success_logged(tmp_path):
    j=ResearchJournal(tmp_path/'audit.db')
    p=plan('nominal_krippendorff','a'*64,{})
    result=j.run_synthetic(p,{'ratings':[['a','a'],['b','b']]})
    assert result['result']['alpha']==1
    assert j.verify()!='0'*64
