from pathlib import Path
Q=(Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml/Main.qml').read_text()
def test_registry_selection_and_status():
    assert 'currentIndex: window.activeVault ? window.sealedVaultList.indexOf(window.activeVault) : -1' in Q
    assert 'columns · Not sealed' in Q
    assert 'text: "Change project"' in Q
    assert 'highlighted: guided.step === index' in Q

def test_registry_navigation_during_jobs():
    assert 'enabled: !prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running && (index === 0' in Q
    assert 'guided.step === 3 && window.activeVault !== "" && scientificBridge.trustedLocal' in Q
