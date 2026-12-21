"""Custodian public-key wrapping for encrypted partition artifacts.

No private keys stored or accepted. Not an OS vault or release interface.
"""
from base64 import b64encode,b64decode
import json,os
from .artifacts import canonical_json,digest
from .partition_envelopes import package_partitions
from .train_capsule import create_capsule,decode_capsule

def _key(pem):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
    if type(pem) is not str or not 1<=len(pem)<=8192:raise ValueError('Public key PEM required')
    key=serialization.load_pem_public_key(pem.encode('ascii'))
    if not isinstance(key,RSAPublicKey) or not 3072<=key.key_size<=4096 or key.public_numbers().e!=65537:
        raise ValueError('RSA 3072-4096 public key required')
    fingerprint=digest(key.public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo))
    return key,fingerprint

def seal_vault(data,kinds,plan,validation_public_pem,test_public_pem):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    a,af=_key(validation_public_pem); b,bf=_key(test_public_pem)
    if af==bf: raise ValueError('Distinct validation and test custodians required')
    raw,sha=create_capsule(data,kinds,plan)
    v,t=os.urandom(32),os.urandom(32)
    package=package_partitions(data,kinds,plan,v,t)
    def encode(envelope,secret,key,fingerprint):
        # Bind wrapped AES secret to the partition-specific AEAD associated-data digest.
        wrapped=key.encrypt(secret,padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=envelope.binding.encode('ascii')))
        return {'binding':envelope.binding,'nonce':b64encode(envelope.nonce).decode('ascii'),
                'ciphertext':b64encode(envelope.ciphertext).decode('ascii'),
                'wrapped_key':b64encode(wrapped).decode('ascii'),'custodian_sha256':fingerprint}
    bundle={'format':'xtrust.vault.package.v1','partition_manifest':json.loads(package.manifest),
            'partition_manifest_sha256':package.manifest_sha256,'capsule_sha256':sha,
            'validation':encode(package.validation,v,a,af),'test':encode(package.test,t,b,bf),
            'authorization':False}
    encoded=canonical_json(bundle)
    return raw,encoded

def verify_vault(raw,expected,capsule):
    from .gates import valid_hash
    if type(raw) is not bytes or not 0<len(raw)<=48_000_000 or digest(raw)!=expected:raise ValueError('Vault package integrity')
    obj=json.loads(raw)
    if type(obj) is not dict or set(obj)!={'format','partition_manifest','partition_manifest_sha256','capsule_sha256','validation','test','authorization'} or obj['format']!='xtrust.vault.package.v1' or obj['authorization'] is not False or canonical_json(obj)!=raw:raise ValueError('Vault envelope format')
    data,kinds,meta=decode_capsule(capsule,obj['capsule_sha256'])
    m=obj['partition_manifest']
    if digest(canonical_json(m))!=obj['partition_manifest_sha256'] or m['authorization'] is not False or m['format']!='xtrust.partition.manifest.v1' or m['train']!=data.version_hash or m['train_rows']!=len(data.rows):
        raise ValueError('Partition manifest mismatch')
    for k in ('dataset','contract','split'):
        if m[k]!=meta[k+'_hash']: raise ValueError('Partition provenance mismatch')
    fps=[]
    for part in ('validation','test'):
        p=obj[part]
        if set(p)!={'binding','nonce','ciphertext','wrapped_key','custodian_sha256'} or not valid_hash(p['custodian_sha256']):raise ValueError('Custodian format')
        nonce=b64decode(p['nonce'],validate=True); cipher=b64decode(p['ciphertext'],validate=True); wrapped=b64decode(p['wrapped_key'],validate=True)
        binding=digest(canonical_json({'purpose':'xtrust.partition.v1','partition':part,'dataset':m['dataset'],'contract':m['contract'],'split':m['split']}))
        if len(nonce)!=12 or len(cipher)<16 or not 384<=len(wrapped)<=512 or p['binding']!=binding or p['binding']!=m[part]['binding'] or digest(nonce+cipher)!=m[part]['ciphertext_sha256']:
            raise ValueError('Partition ciphertext mismatch')
        fps.append(p['custodian_sha256'])
    if fps[0]==fps[1]: raise ValueError('Custodian reuse')
    return {'status':'INTEGRITY_VERIFIED','capsule_sha256':obj['capsule_sha256'],'custodians':fps,
            'validation_rows':m['validation']['rows'],'test_rows':m['test']['rows'],'release':'BLOCKED',
            'note':'Ciphertext integrity only; legacy plaintext snapshot remains. No decryption, ACL or key custody qualification.'}
