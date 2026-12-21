"""Structural coverage only. These tests are NOT Qt physical acceptance."""
from pathlib import Path
from xtrust.domain.data_intelligence import MODULES_V22
from xtrust.domain.engine_inventory import ALL_METHODS, METHODS
from xtrust.domain.workbench_catalog import actions
from xtrust.application.scientific_advisor import NOTES


def test_static_route_inventory_not_claimed_as_functional_acceptance():
    tabs=[tab for module in MODULES_V22 for tab in module.tabs]
    assert len(tabs)==72 and len(set(tabs))==72
    assert len(ALL_METHODS)==47 and set(NOTES)==ALL_METHODS
    for tab,methods in METHODS.items():
        declarations=actions(tab)
        for method in methods:
            assert any(a['action']=='sealed_'+method for a in declarations)
            assert NOTES[method]


def test_explicit_qml_export_and_interaction_wiring():
    qml=Path(__file__).resolve().parents[2]/'src/xtrust/ui/qml'
    main=(qml/'Main.qml').read_text(encoding='utf-8')
    graph=(qml/'ScientificPlot.qml').read_text(encoding='utf-8')
    for name in ('exportPNGDialog','exportSVGDialog','exportPDFDialog','exportCSVDialog',
                 'copyVerifiedTable','analysisPresentation','advisor_details','verifiedScientificPlot'):
        assert name in main
    for name in ('onWheel','onPositionChanged','onPressed','onExited',
                 'Full screen','fullscreenGraph','Reset','allowFullscreen'):
        assert name in graph
    assert 'Production execution blocked' not in main  # optimistic text prohibited
