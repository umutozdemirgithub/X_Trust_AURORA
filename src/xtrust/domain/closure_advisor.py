"""Read-only synthetic advisor; never grants access or executes a pipeline."""
from .closure_inventory import coverage_inventory

MODES = ('Automatic', 'Smart Guided', 'Expert')


def advise(module, tab, mode):
    if mode not in MODES:
        raise ValueError('Unknown mode')
    row = next((r for r in coverage_inventory() if (r['module'], r['tab']) == (module, tab)), None)
    if row is None:
        raise ValueError('Unknown tab')
    methods = row['demonstrations']
    return {'mode': mode, 'module': module, 'tab': tab,
            'suggested_methods': methods if mode != 'Expert' else (),
            'available_demonstrations': methods,
            'next_action': ('REVIEW_SYNTHETIC_DEMO' if methods else 'IMPLEMENT_AND_QUALIFY'),
            'requires_confirmation': True, 'auto_execute': False,
            'production_access': 'BLOCKED', 'status': row['status']}
