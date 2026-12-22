from pathlib import Path

def test_steps_preserve_seal_and_preview_boundary():
    q=(Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml/Main.qml').read_text()
    assert 'property int step: 0' in q
    assert 'Continue to data roles' in q
    assert 'Continue to data protection' in q
    assert 'if (guided.outcome.status === "COMPLETED") { window.refreshDatasets(); if(window.activateVault(guided.outcome.result.vault)) guided.step=3;' in q
    assert 'window.activeAudit.custodians' in q
    assert 'guided.step === 3 && window.activeVault !== "" && scientificBridge.trustedLocal' in q
    assert 'validationPct.value + testPct.value < 100' in q
