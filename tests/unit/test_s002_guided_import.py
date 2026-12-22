from xtrust.application.guided_import import inspect_csv, import_parameters


def test_guided_import(tmp_path):
    csv = tmp_path / 'data.csv'
    csv.write_text('x;y\n1;2\n3;4\n')
    info = inspect_csv(csv, ';')
    assert info['columns'] == ['x', 'y']
    assert info['rows'] == 2
    assert info['kinds'] == ['integer', 'integer']
    key = tmp_path / 'public.pem'
    key.write_text('public key placeholder')
    args = import_parameters(str(csv), info['sha256'], ['feature', 'target'], info['kinds'], str(key), str(key), ';')
    assert args['sha256'] == info['sha256'] and args['method'] == 'random'
    assert args['validation_public_pem'] == 'public key placeholder'


def test_split_options_and_missing(tmp_path):
    import pytest
    csv = tmp_path / 'data.csv'
    csv.write_text('x,y\n1,\n3,4\n')
    info = inspect_csv(csv)
    assert info['missing'] == 1
    assert info['column_missing'] == [0, 1]
    assert 'rows_preview' not in info
    key = tmp_path / 'key.pem'
    key.write_text('placeholder')
    args = (str(csv), info['sha256'], ['feature', 'target'], info['kinds'], str(key), str(key))
    result = import_parameters(*args, method='temporal', validation=.1, test=.3, seed=7)
    assert (result['method'], result['validation'], result['test'], result['seed']) == ('temporal', .1, .3, 7)
    with pytest.raises(ValueError):
        import_parameters(*args, validation=.8, test=.3)
    with pytest.raises(ValueError):
        import_parameters(*args, method='unknown')


def test_train_preview_excludes_holdout_and_sensitive():
    from xtrust.domain.dataset import Dataset, Role
    from xtrust.domain.schema import Kind
    from xtrust.domain.split_generation import generate_split
    from xtrust.domain.train_capsule import create_capsule
    from xtrust.application.guided_import import train_preview
    import pytest
    data = Dataset(('x','y','time','secret'), tuple((i,i*2,i,'private') for i in range(100)), (Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
    kinds = (Kind.INTEGER,Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
    plan = generate_split(data,kinds,method='temporal')
    raw, sha = create_capsule(data,kinds,plan)
    result = train_preview(raw,sha)
    assert result['scope'] == 'TRAIN_ONLY'
    assert result['columns'] == ['x','y','time']
    assert len(result['rows']) == 20
    assert result['total_rows'] == len(plan.train)
    assert result['features'] == 1
    assert result['missing'] == 0
    assert result['total_columns'] == 3
    assert [int(row[0]) for row in result['rows']] == list(plan.train[:20])
    with pytest.raises(ValueError):
        train_preview(raw+b' ',sha)


def test_xlsx_selection(tmp_path):
    from openpyxl import Workbook
    import pytest
    p = tmp_path / 'data.xlsx'
    book = Workbook(); ws = book.active; ws.title = 'Measurements'
    ws.append(['x','y']); ws.append([1,True]); ws.append([2,None]); book.save(p)
    info = inspect_csv(p, sheet='Measurements')
    assert info['kinds'] == ['integer','boolean']
    assert info['column_missing'] == [0,1]
    with pytest.raises(ValueError): inspect_csv(p, sheet='unknown')
    ws['A2'] = '=1+1'; book.save(p)
    with pytest.raises(ValueError): inspect_csv(p, sheet='Measurements')


def test_local_custodian_keys(tmp_path):
    from pathlib import Path
    from cryptography.hazmat.primitives import serialization as s
    from xtrust.application.guided_import import create_local_custodian_keys
    passwords = {'validation':'validation password 123', 'test':'test password 456'}
    result = create_local_custodian_keys(tmp_path, **{r+'_password':v for r,v in passwords.items()})
    keys = []
    for role in ('validation', 'test'):
        entry = result['keys'][role]
        pub = Path(entry['public'])
        private = Path(entry['private'])
        key = s.load_pem_private_key(private.read_bytes(), password=passwords[role].encode())
        public = s.load_pem_public_key(pub.read_bytes())
        assert public.key_size == 3072
        assert public.public_numbers() == key.public_key().public_numbers()
        assert private.read_bytes().startswith(b'-----BEGIN ENCRYPTED PRIVATE KEY-----')
        keys.append(public.public_numbers())
    assert keys[0] != keys[1]
    assert create_local_custodian_keys(tmp_path, **{r+'_password':v for r,v in passwords.items()})['directory'] != result['directory']
