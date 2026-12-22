from pathlib import Path

def test_cv_audit_view_uses_verified_report_counts():
    qml=(Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml/Main.qml').read_text()
    section=qml.split('id: cvModelResult',1)[1].split('Smart Advisor · descriptive',1)[0]
    assert 'model:cvModelResult.modelData.selection_counts || []' in section
    assert 'to:modelData.input_count; value:modelData.selected_count' in section
    assert 'not a final feature set' in section
    assert 'required property int index' in section
