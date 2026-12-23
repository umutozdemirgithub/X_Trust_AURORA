import pytest
from xtrust.domain.research_survival import kaplan_meier


def test_tied_event_and_censor():
    r = kaplan_meier([1, 1, 2, 3], [1, 0, 1, 0])
    assert [x['at_risk'] for x in r['rows']] == [4, 2, 1]
    assert [x['survival'] for x in r['rows']] == pytest.approx([.75, .375, .375])
    assert r['median'] == 2
    assert r['rows'][0]['ci_lower'] < .75 < r['rows'][0]['ci_upper']


def test_all_censored():
    r = kaplan_meier([1, 2], [0, 0])
    assert r['median'] is None
    assert r['rows'][-1]['survival'] == 1
    assert r['rows'][-1]['ci_lower'] is None


def test_all_events():
    r = kaplan_meier([1, 2], [1, 1])
    assert r['median'] == 1
    assert r['rows'][-1]['survival'] == 0


@pytest.mark.parametrize('t,e', [([-1,2],[1,0]),([1,2],[2,0]),([1,2],[1]),([float('nan'),2],[1,0])])
def test_invalid(t,e):
    with pytest.raises(ValueError):
        kaplan_meier(t,e)
