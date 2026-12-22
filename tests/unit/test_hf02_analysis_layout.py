from pathlib import Path
Q = (Path(__file__).resolve().parents[2] / 'src/xtrust/ui/qml/Main.qml').read_text()
def test_run_precedes_bounded_column_panel():
    assert Q.index('objectName: "guidedRunAnalysis"') < Q.index('id: analysisColumnScroll') < Q.index('id: analysisColumns')
    assert 'Math.min(180, analysisGrid.implicitHeight + 8)' in Q
    assert 'onClicked: actionLayout.runGuided()' in Q
    assert 'Select at least one column below.' in Q
