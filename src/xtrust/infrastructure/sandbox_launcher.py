"""Synthetic-only launch preparation. No production authorization or automatic launch."""
from pathlib import Path
import stat
import hashlib
import json
import os
from xtrust.infrastructure.sandbox_config import build_config


def _plain(path: Path, directory: bool) -> None:
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
            or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))):
        raise ValueError('Unsafe staging entry')


def _bounded_read(path: Path, limit: int) -> bytes:
    """Check opened handle identity; ancestor replacement remains an open risk."""
    _plain(path, False)
    before = path.lstat()
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(stream.fileno())
        if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1
                or getattr(opened, 'st_file_attributes', 0) & 0x400
                or not os.path.samestat(before, opened) or opened.st_size > limit):
            raise ValueError('Unsafe opened file')
        # Read only the verified handle size plus one byte for growth detection.
        # A large caller budget must not allocate that amount for every small file.
        payload = stream.read(opened.st_size + 1)
        after = os.fstat(stream.fileno())
        if (len(payload) > limit or len(payload) != opened.st_size
                or after.st_size != opened.st_size or after.st_mtime_ns != opened.st_mtime_ns
                or not os.path.samestat(after, path.lstat())):
            raise ValueError('File changed during read')
        return payload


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
    raw = _bounded_read(manifest, 4096)
    payload = _bounded_read(probe, 65536)
    if len(raw) > 4096 or not 0 < len(payload) <= 65536:
        raise ValueError('Staging size exceeded')
    digest = hashlib.sha256(payload).hexdigest()
    from xtrust.infrastructure.isolation_evidence import _unique
    manifest_data = json.loads(raw, object_pairs_hook=_unique)
    if (type(manifest_data) is not dict or type(manifest_data.get('schema')) is not int
            or type(manifest_data.get('bytes')) is not int
            or manifest_data != {'schema': 1, 'purpose': 'SYNTHETIC_ONLY', 'bytes': len(payload), 'sha256': digest}):
        raise ValueError('Staging integrity mismatch')
    return digest


def prepare_windows_config(root: Path) -> bytes:
    """Return XML only; ACL and race-free native launch remain unqualified."""
    verify_stage(root)
    root = Path(root).absolute()
    return build_config(str(root / 'input'), str(root / 'output'))


def collect_evidence(root: Path, expected_digest: str):
    """Read only a bounded regular evidence file; never grant access.

    Caller must independently establish sandbox termination and host ACLs.
    Path checks do not eliminate concurrent replacement races.
    """
    from xtrust.infrastructure.isolation_evidence import decode_evidence
    root = Path(root).absolute()
    output = root / 'output'
    for path in (output, root, *root.parents):
        _plain(path, True)
    if {p.name for p in output.iterdir()} != {'evidence.json'}:
        raise ValueError('Unexpected evidence output')
    path = output / 'evidence.json'
    _plain(path, False)
    if path.lstat().st_nlink != 1:
        raise ValueError('Unexpected hard link')
    payload = _bounded_read(path, 8192)
    return decode_evidence(payload, expected_digest)


def prepare_observation_config(root: Path, script: str) -> bytes:
    """Embed the trusted repository guest script; never use dataset text as commands."""
    import base64
    import xml.etree.ElementTree as ET
    if type(script) is not str or not script or len(script) > 8192:
        raise ValueError('Invalid trusted observation script')
    xml = ET.fromstring(prepare_windows_config(root))
    command = ET.SubElement(ET.SubElement(xml, 'LogonCommand'), 'Command')
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    command.text = 'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand ' + encoded
    return ET.tostring(xml, encoding='utf-8', xml_declaration=True)
