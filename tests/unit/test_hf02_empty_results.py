import pytest
from xtrust.domain.artifacts import canonical_json, digest
from xtrust.application.verified_exports import verified_view, table_text

@pytest.mark.parametrize('method,expected', [('target_copy','does not rule out other leakage'), ('hypotheses','No recommendations triggered'), ('blueprint','No recommendations triggered')])
def test_empty_screening_result(method, expected):
    p=dict(method=method,result=[],scope='TRAIN_CAPSULE_INTERNAL',limitations='Screening only',complete_cases=70,train_rows=70,columns=['x'])
    receipt=dict(payload=p,sha256=digest(canonical_json(p)))
    view=verified_view(receipt)
    assert view['plot_status']=='TABLE_ONLY'
    assert expected in view['rows'][0]['value']
    assert expected in table_text(receipt)
    p['result']=['tampered']
    with pytest.raises(ValueError): verified_view(receipt)
