from pathlib import Path
Q=(Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml/Main.qml').read_text()
def test_local_consent_required_at_seal():
    assert 'property bool keysReady: (custodyMode !== "local" || keyConsent.checked)' in Q
    assert 'guided.rolesReady && guided.keysReady' in Q

def test_switch_clears_custody_feedback():
    assert Q.count('guided.keyStatus=""; guided.custodyFolder=""; keyConsent.checked=false') == 2

def test_split_feedback():
    assert 'Validation and test must leave a positive training fraction.' in Q
    assert 'Math.max(0,100-validationPct.value-testPct.value)' in Q
