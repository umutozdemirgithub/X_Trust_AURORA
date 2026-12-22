from pathlib import Path
Q = (Path(__file__).resolve().parents[2] / 'src/xtrust/ui/qml/Main.qml').read_text()
def test_run_follows_bounded_column_panel():
    assert Q.index('id: analysisColumnScroll') < Q.index('id: analysisColumns') < Q.index('objectName: "guidedRunAnalysis"')
    assert 'Math.min(180, analysisGrid.implicitHeight + 8)' in Q
    assert 'onClicked: actionLayout.runGuided()' in Q
    assert 'Select at least one column.' in Q
