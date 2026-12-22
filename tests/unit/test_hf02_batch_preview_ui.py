from pathlib import Path


def test_batch_preview_uses_current_selection_and_authorized_catalog():
    root = Path(__file__).resolve().parents[2] / 'src/xtrust/ui'
    qml = (root / 'qml/Main.qml').read_text()
    bridge = (root / 'scientific_bridge.py').read_text()
    assert 'scientificBridge.batchPlan(closureTab.currentText, window.activeVault, cols)' in qml
    assert 'plan_batch(self.workbenchStatus(tab)[\'routes\'], vault, columns,' in bridge
    assert 'schema=schema[\'result\'][\'columns\']' in bridge
    assert 'not scientific compatibility' in qml
