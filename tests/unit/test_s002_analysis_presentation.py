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
