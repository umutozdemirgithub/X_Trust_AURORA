"""Local research custody. Password-protected PKCS#8; no keys stored in project DB.

Windows ACLs are set before writing keys and checked by SID, not localized names.
This is not an OS-isolation, independent-custodian or secure-erasure attestation.
"""
import base64
import os
from pathlib import Path
import shutil
import stat
import subprocess
import uuid

from xtrust.domain.artifacts import canonical_json
from xtrust.domain.vault_package import _key
from xtrust.infrastructure.sandbox_launcher import _bounded_read, _plain

_WINDOWS_ACL = r"""
$ErrorActionPreference='Stop'
$path=$env:XTRUST_CUSTODY_PATH
$mode=$env:XTRUST_CUSTODY_MODE
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
$trusted=@($sid.Value,'S-1-5-18','S-1-5-32-544') | Select-Object -Unique
if ($mode -eq 'create') {
    if (Test-Path -LiteralPath $path) { throw 'Already exists' }
    $drive=[System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($path))
    if ($drive.DriveType -ne [System.IO.DriveType]::Fixed -or $drive.DriveFormat -ne 'NTFS') { throw 'Local fixed NTFS drive required' }
    $acl=[Security.AccessControl.DirectorySecurity]::new()
    $acl.SetOwner($sid)
    $acl.SetAccessRuleProtection($true,$false)
    foreach($v in $trusted) {
        $rule=[Security.AccessControl.FileSystemAccessRule]::new(
            [Security.Principal.SecurityIdentifier]::new($v),'FullControl',
            [Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit',
            [Security.AccessControl.PropagationFlags]::None,
            [Security.AccessControl.AccessControlType]::Allow)
        $acl.AddAccessRule($rule)
    }
    [System.IO.Directory]::CreateDirectory($path,$acl) | Out-Null
}
$items=@(Get-Item -LiteralPath $path -Force)
if ($mode -eq 'verify') { $items+=@(Get-ChildItem -LiteralPath $path -Force) }
foreach($item in $items) {
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse entry' }
    $acl=Get-Acl -LiteralPath $item.FullName
    if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -notin $trusted) { throw 'Unexpected owner' }
    if ($item.FullName -eq $path -and (!$item.PSIsContainer -or !$acl.AreAccessRulesProtected)) { throw 'Unprotected root' }
    $rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if (!$rules.Count) { throw 'No ACL rules' }
    foreach($rule in $rules) {
        if ($rule.IdentityReference.Value -notin $trusted -or $rule.AccessControlType -ne 'Allow') { throw 'Unexpected ACL' }
    }
}
Write-Output 'CUSTODY_ACL_VERIFIED'
"""


def _windows_acl(path, mode):
    env = dict(os.environ, XTRUST_CUSTODY_PATH=str(path), XTRUST_CUSTODY_MODE=mode)
    encoded = base64.b64encode(_WINDOWS_ACL.encode('utf-16-le')).decode('ascii')
    # Windows PowerShell 5.1 provides Directory.CreateDirectory(path, DirectorySecurity).
    exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        p = subprocess.run([str(exe), '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
                           env=env, capture_output=True, text=True, timeout=30,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except subprocess.TimeoutExpired as exc:
        raise PermissionError('Windows custody ACL check timed out') from exc
    if p.returncode or 'CUSTODY_ACL_VERIFIED' not in p.stdout:
        raise PermissionError('Private NTFS ACL could not be established or verified')


def _safe_parent(directory):
    parent = Path(directory).absolute()
    for p in (parent, *parent.parents):
        _plain(p, True)
    return parent


def _password(value):
    if type(value) is not str or not 12 <= len(value) <= 128 or not value.strip():
        raise ValueError('Use a separate passphrase of 12–128 characters for each custodian')
    return value.encode('utf-8')


def _write_new(path, payload):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0)
    with os.fdopen(os.open(path, flags, 0o600), 'wb') as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())


def public_key_info(path):
    raw = _bounded_read(Path(path), 8192).decode('ascii')
    key, fingerprint = _key(raw)
    return {'path': str(Path(path).absolute()), 'fingerprint': fingerprint, 'bits': key.key_size}


def public_pair(validation, test):
    a, b = public_key_info(validation), public_key_info(test)
    if a['fingerprint'] == b['fingerprint']:
        raise ValueError('Validation and test require distinct RSA public keys')
    return {'validation': a, 'test': b}


def load_custodian_private(path, password=None):
    """Bounded read; passphrase stays outside request JSON and persisted receipts."""
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
    raw = _bounded_read(Path(path), 65536)
    key = load_pem_private_key(raw, password=None if password is None else password.encode('utf-8'))
    if not isinstance(key, RSAPrivateKey) or not 3072 <= key.key_size <= 4096 or key.public_key().public_numbers().e != 65537:
        raise ValueError('RSA 3072–4096 private key required')
    return key


def verify_key_pair(private_path, public_path, password):
    from cryptography.hazmat.primitives import serialization as s
    from xtrust.domain.artifacts import digest
    key = load_custodian_private(private_path, password)
    fingerprint = digest(key.public_key().public_bytes(s.Encoding.DER, s.PublicFormat.SubjectPublicKeyInfo))
    if fingerprint != public_key_info(public_path)['fingerprint']:
        raise ValueError('Private and public keys do not match')
    return {'fingerprint': fingerprint, 'status': 'MATCH', 'bits': key.key_size}


def create_protected_keys(directory, validation_password, test_password):
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization as s
    a, b = _password(validation_password), _password(test_password)
    if a == b:
        raise ValueError('Use two different passphrases')
    parent = _safe_parent(directory)
    root = parent / ('xtrust-custodian-' + uuid.uuid4().hex)
    created = False
    try:
        if os.name == 'nt':
            # Mark only after the unique direct-child directory was created and verified.
            _windows_acl(root, 'create')
        else:
            root.mkdir(mode=0o700)
        created = True
        _plain(root, True)
        entries = {}
        for role, password in (('validation', a), ('test', b)):
            key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
            private, public = root / f'{role}_private.pem', root / f'{role}_public.pem'
            _write_new(private, key.private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.BestAvailableEncryption(password)))
            _write_new(public, key.public_key().public_bytes(s.Encoding.PEM, s.PublicFormat.SubjectPublicKeyInfo))
            info = verify_key_pair(private, public, password.decode('utf-8'))
            entries[role] = {'public': str(public), 'private': str(private), 'fingerprint': info['fingerprint'], 'bits': 3072}
        if entries['validation']['fingerprint'] == entries['test']['fingerprint']:
            raise RuntimeError('Public keys must be distinct')
        _write_new(root / 'custody_public_manifest.json', canonical_json({
            'format':'xtrust.local.custody.v1', 'private_encoding':'encrypted_pkcs8',
            'fingerprints':{role: entry['fingerprint'] for role, entry in entries.items()},
            'independent_custody_qualified':False}))
        if os.name == 'nt':
            _windows_acl(root, 'verify')
            protection = 'WINDOWS_NTFS_ACL_VERIFIED'
        else:
            if stat.S_IMODE(root.stat().st_mode) != 0o700 or any(stat.S_IMODE(p.stat().st_mode) != 0o600 for p in root.iterdir()):
                raise PermissionError('Unexpected local permissions')
            protection = 'POSIX_MODE_VERIFIED'
        return {'directory': str(root), 'protection': protection, 'keys': entries}
    except Exception:
        # Cleanup only our newly created directory; no existing custodian data touched.
        if created:
            shutil.rmtree(root)
        raise
