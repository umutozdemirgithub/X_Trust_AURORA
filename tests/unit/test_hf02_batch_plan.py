import pytest
from xtrust.application.analysis_batch import plan_batch


def route(action, status='TRUSTED_LOCAL_AVAILABLE'):
    return dict(action=action, required=['vault','columns'], execution_status=status)


def test_defaults_and_required_settings():
    rows = plan_batch([route('sealed_pca'), route('sealed_range_audit')], 'vault', ['x','y'])
    assert rows[0]['parameters']['options'] == {'components':2}
    assert rows[1]['status'] == 'NEEDS_SETTINGS'


def test_blocked_and_duplicates():
    r = route('sealed_pca', 'BLOCKED')
    assert plan_batch([r,r], 'vault', ['x']) == [dict(action='sealed_pca',status='BLOCKED',message='Research access unavailable')]


def test_overrides_are_method_specific():
    rows = plan_batch([route('sealed_pca'),route('sealed_acf')], 'vault',['x'], {'sealed_pca':{'components':'1'}})
    assert rows[0]['parameters']['options'] == {'components':1}
    assert rows[1]['parameters']['options'] == {'lags':10}


def test_empty_vault():
    with pytest.raises(ValueError): plan_batch([], '', ['x'])


def test_unknown_method_not_ready():
    assert plan_batch([route('sealed_unknown')], 'vault',['x'])[0]['status'] == 'NEEDS_SETTINGS'


def test_schema_preflight_and_target_order():
    schema=[{'name':'target','role':'target','kind':'integer'},
            {'name':'x','role':'feature','kind':'float'}]
    rows=plan_batch([route('sealed_feature_target'),route('sealed_pca'),route('sealed_acf')],
                    'vault',['target','x'],schema=schema,split_method='random')
    assert rows[0]['parameters']['columns']==['x','target']
    assert rows[1]['status']==rows[2]['status']=='NEEDS_SETTINGS'
