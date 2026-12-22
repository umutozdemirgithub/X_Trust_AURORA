"""HF01 continuation: no actual dataset or external custodian key is exported."""
import csv
import io
import pytest
from xtrust.application.verified_exports import table_text, save_new, render, verified_view
from xtrust.domain.artifacts import canonical_json, digest


def sample(method='kde', result=None):
    if result is None:
        result={'points': [[0, .12], [1, .4], [2, .12]]}
    payload={'method':method,'result':result, 'scope':'TRAIN_CAPSULE_INTERNAL',
             'train_rows':120,'complete_cases':119,'limitations':'No causal or holdout inference.'}
    return {'payload':payload,'sha256':digest(canonical_json(payload))}


@pytest.mark.parametrize('kind,magic', [('png',b'\x89PNG\r\n\x1a\n'), ('svg',b'<?xml'), ('pdf',b'%PDF')])
def test_render_train_receipt(kind,magic,tmp_path):
    receipt=sample()
    data=render(receipt,kind)
    assert data.startswith(magic)
    assert len(data)>500
    path=tmp_path/('result.'+kind)
    assert save_new(path,receipt,kind)==path
    assert path.read_bytes().startswith(magic) and len(path.read_bytes()) > 500
    with pytest.raises(FileExistsError):save_new(path,receipt,kind)


def test_csv_strips_spreadsheet_execution_and_rejects_tampering(tmp_path):
    r=sample('summary',{'danger':'=HYPERLINK("https://bad.example", "run")','median':3})
    content=table_text(r)
    parsed=list(csv.reader(io.StringIO(content)))
    assert parsed[1][1].startswith("'=")
    assert save_new(tmp_path/'table.csv',r,'csv').read_bytes().startswith(b'\xef\xbb\xbf')
    r['payload']['train_rows']=999
    with pytest.raises(ValueError):table_text(r)
    with pytest.raises(ValueError):render(r,'pdf')
    with pytest.raises(ValueError):save_new(tmp_path/'x.png',r,'png')


def test_holdout_or_unbound_receipt_not_exported():
    r=sample();r['payload']['scope']='HOLDOUT';r['sha256']=digest(canonical_json(r['payload']))
    with pytest.raises(ValueError):verified_view(r)
    with pytest.raises(ValueError):render(r,'svg')
    with pytest.raises(ValueError):render(sample(),'jpg')


@pytest.mark.parametrize('method,result',[
    ('seasonality',{'seasonal':[1,0,-1],'period':3}),
    ('class_balance',{'counts':{'A':4,'B':2},'ratio':2}),
    ('tsne',{'embedding':[[1,2],[3,4]]}),
    ('isolation_forest',{'scores':[0.1,0.5,0.2]}),
    ('missingness',{'missing_counts':{'a':2,'b':1},'complete_rows':5}),
])
def test_method_specific_plot(method,result):
    r=sample(method,result)
    v=verified_view(r)
    assert v['points'] and v['method']==method
    assert render(r,'png').startswith(b'\x89PNG')

@pytest.mark.parametrize('dpi',[300,600])
def test_publication_png_resolution(dpi):
    from PIL import Image
    with Image.open(io.BytesIO(render(sample(), 'png', dpi=dpi))) as image:
        assert abs(image.info['dpi'][0]-dpi)<1
        assert image.width == round(9.1*dpi)

@pytest.mark.parametrize('dpi',[0, 1200, True, '600'])
def test_invalid_resolution_rejected(dpi):
    with pytest.raises(ValueError):
        render(sample(), 'png', dpi=dpi)
