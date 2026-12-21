"""Synthetic qualification staging only; not a Windows ACL attestation."""
from pathlib import Path
import hashlib
import json
import tempfile
import shutil


def stage_probe(parent: Path, payload: bytes) -> Path:
    if type(payload) is not bytes or not 0 < len(payload) <= 65536:
        raise ValueError('Invalid synthetic probe payload')
    parent = Path(parent)
    if not parent.is_dir() or any(p.is_symlink() for p in (parent, *parent.parents)):
        raise ValueError('Expected existing non-symlink parent')
    root = Path(tempfile.mkdtemp(prefix='xtrust-probe-', dir=parent))
    try:
        (root / 'input').mkdir(mode=0o700)
        (root / 'output').mkdir(mode=0o700)
        with (root / 'input' / 'probe.bin').open('xb') as stream:
            stream.write(payload)
        manifest = {'schema': 1, 'purpose': 'SYNTHETIC_ONLY',
                    'bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest()}
        with (root / 'manifest.json').open('x', encoding='utf-8') as stream:
            json.dump(manifest, stream, sort_keys=True)
        return root
    except BaseException:
        shutil.rmtree(root)
        raise
