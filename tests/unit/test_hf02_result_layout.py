from pathlib import Path
Q = (Path(__file__).resolve().parents[2] / 'src/xtrust/ui/qml/Main.qml').read_text()
def test_exports_precede_long_results():
    assert Q.index('text: "Copy table"') < Q.index('id: scientificPlot') < Q.index('text: "Numerical results"')
    assert 'visible: mode.currentText === "Expert" && actionLayout.outcome.status === "COMPLETED" && !actionLayout.scientificView.method' in Q

def test_exports_retain_verified_receipt():
    for kind in ('png','svg','pdf','csv'):
        assert f'actionLayout.outcome.result, "{kind}")' in Q
    assert 'copyVerifiedTable(actionLayout.outcome.result)' in Q
