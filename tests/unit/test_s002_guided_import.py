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
