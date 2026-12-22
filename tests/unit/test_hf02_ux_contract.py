from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def test_guided_controls_and_safe_route():
    q=(ROOT/'src/xtrust/ui/qml/Main.qml').read_text()
    assert 'objectName: "guidedRunAnalysis"' in q
    assert 'routes[i].execution_status === "TRUSTED_LOCAL_AVAILABLE"' in q
    assert 'scientificBridge.guidedAnalysis(' in q
    assert 'Continue to Data Analysis' in q
    assert 'readonly property bool reducedMotion: false' in q
    assert 'id: columnSearch' in q

def test_build_exit_and_reset():
    s=(ROOT/'packaging/build_windows.ps1').read_text()
    assert "$ErrorActionPreference = 'Continue'" in s and '$buildExit = $LASTEXITCODE' in s
    q=(ROOT/'src/xtrust/ui/qml/ScientificPlot.qml').read_text()
    assert 'plot.zoom = 1; plot.panX = 0; plot.panY = 0' in q
