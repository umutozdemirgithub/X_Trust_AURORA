from pathlib import Path
Q=(Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml/Main.qml').read_text()
def test_automatic_defaults_and_required_inputs():
    assert 'actionLayout.automaticMode && o.modelData.default !== "" ? o.modelData.default : o.entered' in Q
    assert '(!actionLayout.automaticMode || modelData.default === "")' in Q
def test_automatic_columns_and_mode_guard():
    assert 'onAutomaticModeChanged: if (automaticMode) Qt.callLater(applySuggestion)' in Q
    assert 'enabled: !actionLayout.automaticMode && !analysisPoll.running' in Q
    assert 'enabled: !analysisPoll.running && !actionLayout.batchRun.running && !prep.cvJob' in Q
