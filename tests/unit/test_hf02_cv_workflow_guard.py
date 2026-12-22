from pathlib import Path
Q=(Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml/Main.qml').read_text()
def test_registration_disallows_concurrent_jobs():
    line=next(x for x in Q.splitlines() if 'text:"Preregister inner CV candidates"' in x)
    assert all(x in line for x in ('!prep.cvJob','!analysisPoll.running','!actionLayout.batchRun.running','preregConfirm.checked'))
def test_temporal_seed_hidden_and_confirmation_locked():
    assert 'id:cvSeed; visible:cvMethod.currentText!=="walk_forward"' in Q
    assert 'enabled:!prep.cvJob && prep.registration.status!=="COMPLETED"; text:"Confirm candidate set' in Q
