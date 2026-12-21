"""Synthetic-only launch preparation. No production authorization or automatic launch."""
from pathlib import Path
import stat
import hashlib
import json
from xtrust.infrastructure.sandbox_config import build_config


def _plain(path: Path, directory: bool) -> None:
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
            or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))):
        raise ValueError('Unsafe staging entry')


def verify_stage(root: Path) -> str:
    root = Path(root).absolute()
    for path in (root, *root.parents):
        _plain(path, True)
    for name in ('input', 'output'):
        _plain(root / name, True)
    if {p.name for p in root.iterdir()} != {'input', 'output', 'manifest.json'}:
        raise ValueError('Unexpected staging entry')
    if {p.name for p in (root / 'input').iterdir()} != {'probe.bin'} or any((root / 'output').iterdir()):
        raise ValueError('Unexpected mapped content')
    manifest, probe = root / 'manifest.json', root / 'input' / 'probe.bin'
    for path in (manifest, probe):
        _plain(path, False)
    with manifest.open('rb') as stream:
        raw = stream.read(4097)
    with probe.open('rb') as stream:
        payload = stream.read(65537)
    if len(raw) > 4096 or not 0 < len(payload) <= 65536:
        raise ValueError('Staging size exceeded')
    digest = hashlib.sha256(payload).hexdigest()
    if json.loads(raw) != {'schema': 1, 'purpose': 'SYNTHETIC_ONLY', 'bytes': len(payload), 'sha256': digest}:
        raise ValueError('Staging integrity mismatch')
    return digest


def prepare_windows_config(root: Path) -> bytes:
    """Return XML only; ACL and race-free native launch remain unqualified."""
    verify_stage(root)
    root = Path(root).absolute()
    return build_config(str(root / 'input'), str(root / 'output'))
