from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_capsule import create_capsule,analyze_capsule
from xtrust.application.verified_exports import verified_view,render

def test_histogram_uses_only_train_and_exports():
    data=Dataset(('x','y','time'),tuple((i,i*2,i) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.TIME))
    kinds=(Kind.INTEGER,)*3
    plan=generate_split(data,kinds,method='temporal')
    raw,sha=create_capsule(data,kinds,plan)
    r=analyze_capsule(raw,sha,method='summary',columns=['x'])
    h=r['payload']['result']['histogram']
    assert sum(h['counts'])==len(plan.train)
    assert h['edges'][0]==0 and h['edges'][-1]==max(plan.train)
    v=verified_view(r)
    assert v['style']=='bar' and sum(p['y'] for p in v['points'])==len(plan.train)
    assert render(r,'png').startswith(b'\x89PNG')
    assert render(r,'svg').startswith(b'<?xml')

def test_boxplot_train_only():
    data=Dataset(('x','y','time'),tuple((i,i*2,i) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.TIME))
    kinds=(Kind.INTEGER,)*3
    plan=generate_split(data,kinds,method='temporal')
    raw,sha=create_capsule(data,kinds,plan)
    r=analyze_capsule(raw,sha,method='summary',columns=['x'])
    b=verified_view(r)['boxplot']
    assert b['low']==0 and b['high']==max(plan.train)
    assert b['low']<=b['q1']<=b['median']<=b['q3']<=b['high']
    assert b['outlier_count']==0
    assert render(r,'png').startswith(b'\x89PNG')

def test_density_and_pp_train_receipts():
    data=Dataset(('x','y','time'),tuple((i,i*2,i) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.TIME))
    kinds=(Kind.INTEGER,)*3
    plan=generate_split(data,kinds,method='temporal')
    raw,sha=create_capsule(data,kinds,plan)
    r=analyze_capsule(raw,sha,method='summary',columns=['x'])
    assert len(verified_view(r)['density'])==128
    assert render(r,'svg').startswith(b'<?xml')
    r=analyze_capsule(raw,sha,method='normal_qq',columns=['x'])
    pp=verified_view(r)['pp']
    assert len(pp)==len(plan.train)
    assert all(0<=p['x']<=1 and 0<p['y']<1 for p in pp)
    assert render(r,'png').startswith(b'\x89PNG')

def test_violin_export_uses_verified_density():
    from xtrust.application.verified_exports import _plot
    data=Dataset(('x','y','time'),tuple((i,i*2,i) for i in range(120)),(Role.FEATURE,Role.TARGET,Role.TIME))
    kinds=(Kind.INTEGER,)*3
    raw,sha=create_capsule(data,kinds,generate_split(data,kinds,method='temporal'))
    r=analyze_capsule(raw,sha,method='summary',columns=['x'])
    fig=_plot(verified_view(r))
    ax=next(a for a in fig.axes if 'Violin plot' in a.get_title())
    assert len(ax.collections)==1
    assert render(r,'svg').startswith(b'<?xml')
