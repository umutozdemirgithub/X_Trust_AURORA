"""Internal test-partition cryptographic reader; not an authorization interface."""
import json
from base64 import b64decode
from .artifacts import canonical_json, digest
from .vault_package import verify_vault
from .train_capsule import decode_capsule
from .dataset import Dataset
from .schema import validate_typed_schema


def read_test_projection(raw, expected, capsule, private_key):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    verify_vault(raw, expected, capsule)
    obj = json.loads(raw)
    part = obj['test']
    manifest = obj['partition_manifest']
    if not isinstance(private_key, rsa.RSAPrivateKey):
        raise ValueError('RSA private key required')
    public = private_key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    if digest(public) != part['custodian_sha256']:
        raise PermissionError('Test custodian mismatch')
    aad = canonical_json({'purpose': 'xtrust.partition.v1', 'partition': 'test', **{k: manifest[k] for k in ('dataset', 'contract', 'split')}})
    secret = private_key.decrypt(b64decode(part['wrapped_key'], validate=True), padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=part['binding'].encode('ascii')))
    plaintext = AESGCM(secret).decrypt(b64decode(part['nonce'], validate=True), b64decode(part['ciphertext'], validate=True), aad)
    payload = json.loads(plaintext)
    if canonical_json(payload) != plaintext or set(payload) != {'columns', 'indices', 'rows'}:
        raise ValueError('Test partition format')
    columns, indices, rows = (payload[k] for k in ('columns', 'indices', 'rows'))
    if len(set(columns)) != len(columns) or len(rows) != manifest['test']['rows'] or len(indices) != len(rows) or any(type(i) is not int or i < 0 for i in indices) or len(set(indices)) != len(indices) or any(len(r) != len(columns) for r in rows):
        raise ValueError('Test partition shape')
    train, kinds, _ = decode_capsule(capsule, obj['capsule_sha256'])
    positions = [columns.index(c) for c in train.columns]
    projected = Dataset(train.columns, tuple(tuple(r[i] for i in positions) for r in rows), train.roles)
    validate_typed_schema(projected, kinds)
    return projected
