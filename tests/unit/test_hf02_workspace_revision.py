from pathlib import Path
Q=(Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml/Main.qml').read_text()
def test_result_tabs_and_export_independence():
    assert '["Visualizations", "Statistics", "Smart Advisor", "Export"]' in Q
    assert Q.count('enabled: resultStudio.hasChart')==2
    assert 'resultStudio.resultTab === 1 ? (actionLayout.scientificView.rows || [])' in Q

def test_explicit_custody_and_step_guard():
    assert 'enabled: scientificBridge.trustedLocal && keyConsent.checked' in Q
    assert 'enabled: modelData === "Data Hub" || !!window.activeVault' in Q
    assert 'guided.validationUrl=""; guided.testUrl=""; guided.custodyMode=' in Q
    assert 'keyConsent.checked=true' not in Q
