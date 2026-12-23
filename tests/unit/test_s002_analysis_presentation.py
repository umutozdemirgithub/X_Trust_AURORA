import pytest
from xtrust.application.analysis_presentation import presentation
from xtrust.domain.artifacts import canonical_json,digest

def receipt(method,result):
    p=dict(method=method,result=result,scope='TRAIN_CAPSULE_INTERNAL',train_rows=10,complete_cases=8,limitations='Exploratory only')
    return dict(payload=p,sha256=digest(canonical_json(p)))

@pytest.mark.parametrize('method,result,n',[('kde',{'points':[[0,1],[2,3]]},2),('normal_qq',[[0,1]],1),('acf',[1,.2],2),('welch',{'frequency':[0,1],'values':[2,3],'unit':'power per Hz'},2),('pca',{'explained_ratio':[.7,.3]},2),('summary',{'median':2},0)])
def test_presentation(method,result,n):
    r=receipt(method,result); v=presentation(r)
    assert len(v['points'])==n and len(v['advice'])==2 and v['rows']
    r['payload']['train_rows']=11
    with pytest.raises(ValueError): presentation(r)

@pytest.mark.parametrize('method',['pearson','spearman','kendall'])
def test_heatmap(method):
    r=receipt(method,[[1,-.8],[-.8,1]])
    r['payload']['columns']=['x','y']; r['sha256']=digest(canonical_json(r['payload']))
    v=presentation(r)
    assert v['matrix']==[[1,-.8],[-.8,1]] and v['labels']==['x','y']
    assert any('causation' in a for a in v['advice'])
    r['payload']['result'][0][1]=2; r['sha256']=digest(canonical_json(r['payload']))
    with pytest.raises(ValueError): presentation(r)


def test_verified_plot_identity():
    r=receipt('summary', {'median':2})
    r['payload']['columns']=['SSRD']
    r['sha256']=digest(canonical_json(r['payload']))
    v=presentation(r)
    assert v['plot_title']=='Training distribution — SSRD'
    assert v['xlabel']==v['feature_label']=='SSRD'
    r['payload']['columns']=['SSRD','POWER']
    with pytest.raises(ValueError): presentation(r)
    r['sha256']=digest(canonical_json(r['payload']))
    assert presentation(r)['feature_label']=='Training feature value'

@pytest.mark.parametrize('method,result,columns,expected',[
    ('missingness',{'column_missing_counts':[0,3],'complete_rows':7},['TEMP','HUM'],['TEMP','HUM']),
    ('vif',[1.2,2.3],['TEMP','HUM'],['TEMP','HUM']),
    ('feature_target',[.2,-.3],['TEMP','HUM','POWER'],['TEMP','HUM']),
    ('class_balance',{'counts':{'a':3,'b':5},'ratio':5/3},[],['a','b']),
])
def test_categorical_plot_labels(method,result,columns,expected):
    r=receipt(method,result); r['payload']['columns']=columns
    r['sha256']=digest(canonical_json(r['payload']))
    v=presentation(r)
    assert v['category_labels']==expected and len(v['points'])==len(expected)
    from xtrust.application.verified_exports import _plot
    assert [t.get_text() for t in _plot(v).axes[0].get_xticklabels()]==expected


def test_iqr_verified_train_only_graph_and_statistics():
    from xtrust.domain.dataset import Dataset, Role
    from xtrust.domain.schema import Kind
    from xtrust.domain.split_generation import generate_split
    from xtrust.domain.train_engine import analyze
    from xtrust.application.verified_exports import _plot
    values = [1., 1., 1., 1., 1., 100., 900., 901., 902., 903.]
    d = Dataset(('x','t'), tuple((v,i) for i,v in enumerate(values)), (Role.FEATURE,Role.TIME))
    kinds = (Kind.FLOAT,Kind.INTEGER)
    plan = generate_split(d,kinds,method='temporal')
    r = analyze(d,kinds,plan,method='iqr_outliers',columns=['x'])
    result = r['payload']['result']
    assert result['count'] == 1 and result['maximum'] == 100
    assert result['observations'] == 6 and result['iqr'] == 0
    r["payload"]["scope"] = "TRAIN_CAPSULE_INTERNAL"
    r["sha256"] = digest(canonical_json(r["payload"]))
    v = presentation(r)
    assert v['plot_status'] == 'AVAILABLE' and v['boxplot']['outlier_count'] == 1
    assert sum(p['y'] for p in v['points']) == 6
    assert v['xlabel'] == 'x' and len(_plot(v).axes) == 2
    assert any('flags, not errors' in a for a in v['advisor_details'])
