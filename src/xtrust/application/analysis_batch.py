"""Conservative batch planning; execution must still use authorized workbench routes."""
from xtrust.application.guided_analysis import parameters, order_columns, check_column_selection


def plan_batch(routes, vault, columns, overrides=None, *, schema=None, split_method=None):
    """Plan available sealed analyses, reporting missing settings explicitly.

    READY means form validation only, not scientific compatibility or execution.
    """
    if not isinstance(vault, str) or not vault:
        raise ValueError('Seal a dataset first')
    overrides = {} if overrides is None else overrides
    if not isinstance(overrides, dict):
        raise ValueError('Invalid method settings')
    result = []
    seen = set()
    for route in routes:
        action = route.get('action', '')
        if not action.startswith('sealed_') or 'columns' not in route.get('required', []):
            continue
        if action in seen:
            continue
        seen.add(action)
        entry = {'action': action}
        if route.get('execution_status') != 'TRUSTED_LOCAL_AVAILABLE':
            entry.update(status='BLOCKED', message='Research access unavailable')
        else:
            try:
                selected=order_columns(action,columns,schema) if schema is not None else columns
                if schema is not None:
                    check_column_selection(action,selected,schema,split_method)
                entry.update(status='READY', parameters=parameters(action, vault, selected, overrides.get(action, {})))
            except (ValueError, TypeError, OverflowError) as exc:
                entry.update(status='NEEDS_SETTINGS', message=str(exc))
        result.append(entry)
    return result
