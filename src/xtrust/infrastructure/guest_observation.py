"""Limited synthetic guest observations, not native isolation attestation."""
import json
import hashlib
from pathlib import Path
from xtrust.infrastructure.sandbox_launcher import _plain, _bounded_read
from xtrust.infrastructure.isolation_evidence import _unique


def inspect_guest(root: Path, expected: str) -> dict:
    root = Path(root).absolute()
    output = root / 'output'
    for path in (output, root, *root.parents):
        _plain(path, True)
    if {p.name for p in output.iterdir()} != {'guest-observation.json'}:
        raise ValueError('Unexpected guest output')
    raw = _bounded_read(output / 'guest-observation.json', 8192)
    data = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=_unique)
    keys = {'schema','purpose','input_sha256','approved_input_read','input_write_denied','guest_identity','scientific_access'}
    if (type(data) is not dict or set(data) != keys or type(data['schema']) is not int or data['schema'] != 1
            or data['purpose'] != 'SYNTHETIC_ONLY' or data['scientific_access'] != 'BLOCKED'
            or type(expected) is not str or len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected)
            or data['input_sha256'] != expected or type(data['approved_input_read']) is not bool
            or type(data['input_write_denied']) is not bool or type(data['guest_identity']) is not str
            or len(data['guest_identity']) > 256):
        raise ValueError('Guest observation mismatch')
    return {'status':'REVIEW_REQUIRED' if data['approved_input_read'] and data['input_write_denied'] else 'BLOCKED',
            'scientific_access':'BLOCKED','reported_input_read':data['approved_input_read'],
            'reported_input_write_denied':data['input_write_denied'],'output_received':True,
            'native_isolation_verified':False, 'observation_sha256':hashlib.sha256(raw).hexdigest()}
