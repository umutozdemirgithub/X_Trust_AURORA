import pytest
from xtrust.application.analysis_presentation import presentation
from xtrust.domain.artifacts import canonical_json,digest

def view(method,result):
    p=dict(scope='TRAIN_CAPSULE_INTERNAL',method=method,result=result,columns=['x'],limitations='Descriptive',complete_cases=20,train_rows=20)
    return presentation(dict(payload=p,sha256=digest(canonical_json(p))))

def test_gap_positions_not_durations():
    v=view('temporal_gaps',dict(gap_indices=[4,12],median_interval=1))
    assert v['points']==[dict(x=4.,y=1.),dict(x=12.,y=1.)]
    assert 'indicator' in v['ylabel']

@pytest.mark.parametrize('method,key',[('mean_interval','mean'),('bootstrap_mean','estimate')])
def test_interval_bounds(method,key):
    v=view(method,{'ci':[2,5],key:3})
    assert v['points']==[dict(x=2.,y=1.),dict(x=5.,y=1.)]
    assert v['plot_status']=='AVAILABLE'

def test_table_only():
    assert view('shapiro',{'pvalue':.2})['plot_status']=='TABLE_ONLY'

def test_invalid_interval():
    with pytest.raises(ValueError): view('mean_interval',{'ci':[5,2],'mean':3})
