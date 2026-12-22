from pathlib import Path
QML = Path(__file__).resolve().parents[2] / 'src/xtrust/ui/qml/Main.qml'

def test_editor_binds_policy():
    s=QML.read_text(encoding='utf-8')
    assert 'columns:prep.columnOverrides' in s
    assert 'prep.columnOverrides=({}); prep.invalidate()' in s
    assert 'columnOverrides = next; invalidate()' in s

def test_editor_types_and_inheritance():
    s=QML.read_text(encoding='utf-8')
    assert 'modelData.kind==="integer" || modelData.kind==="float"' in s
    assert 'if (value === "inherit") delete entry[key]' in s
    assert 'Object.prototype.hasOwnProperty.call(next, name)' in s
