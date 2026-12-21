import pytest
from xtrust.application.guided_analysis import fields, parameters
from xtrust.domain.engine_inventory import ALL_METHODS

def test_all_methods_form():
    for method in ALL_METHODS:
        action='sealed_'+method
        values={f['name']:f['default'] or '4' for f in fields(action)}
        assert parameters(action,'vault',['x'],values)['columns']==['x']

def test_invalid():
    for values in ({'lower':'nan','upper':'4'},{'lower':'','upper':'4'},{'extra':'1'}):
        with pytest.raises(ValueError): parameters('sealed_range_audit','vault',['x'],values)
    with pytest.raises(ValueError): parameters('sealed_summary','vault',['x','x'],{})
