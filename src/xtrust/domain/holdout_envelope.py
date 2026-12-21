"""AES-256-GCM envelope primitive, NOT a qualified Holdout Vault.

No release API. Key ownership, OS ACLs, process segregation, destruction, and
G05/G06 authorization remain separate release blockers. Never persist key in
the same store as ciphertext.
"""
from dataclasses import dataclass
import os
from .artifacts import canonical_json, digest
from .dataset_contract import bind_contract, require_train_only

@dataclass(frozen=True)
class HoldoutEnvelope:
    binding: str
    nonce: bytes
    ciphertext: bytes

def seal_holdout(data, kinds, plan, key):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if type(key) is not bytes or len(key)!=32: raise ValueError('256-bit key required')
    contract=bind_contract(data,kinds)
    require_train_only(data,plan,contract,())
    aad=canonical_json({'purpose':'holdout-v1','dataset':data.version_hash,
                        'contract':contract.contract_hash,'split':plan.split_hash})
    payload=canonical_json({'columns':data.columns,'indices':plan.test,'rows':[data.rows[i] for i in plan.test]})
    nonce=os.urandom(12)
    return HoldoutEnvelope(digest(aad),nonce,AESGCM(key).encrypt(nonce,payload,aad))
