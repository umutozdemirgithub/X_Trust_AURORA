from xtrust.application.guided_analysis import fields, parameters
from xtrust.domain.engine_inventory import ALL_METHODS

def test_all_parameter_labels_and_defaults():
    for method in ALL_METHODS:
        action = 'sealed_' + method
        specs = fields(action)
        assert all(f['label'] and f['kind'] in ('int','float') for f in specs)
        values = {f['name']: f['default'] or '4' for f in specs}
        assert parameters(action, 'vault', ['x'], values)['columns'] == ['x']
