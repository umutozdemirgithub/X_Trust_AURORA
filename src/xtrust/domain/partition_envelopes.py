"""Internal partition packaging: train projection + independently encrypted holdouts.

Not a vault or a release interface. Must be called inside qualified ingestion,
before any full snapshot is persisted. Key custody remains external.
"""
from dataclasses import dataclass
import os
from .dataset import Dataset
from .dataset_contract import bind_contract,require_train_only
from .artifacts import canonical_json,digest
from .holdout_envelope import HoldoutEnvelope

@dataclass(frozen=True)
class PartitionPackage:
    train: Dataset
    validation: HoldoutEnvelope
    test: HoldoutEnvelope
    manifest: bytes
    manifest_sha256: str

def package_partitions(data,kinds,plan,validation_key,test_key):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if any(type(k) is not bytes or len(k)!=32 for k in (validation_key,test_key)) or validation_key==test_key:
        raise ValueError('Independent 256-bit partition keys required')
    contract=bind_contract(data,kinds)
    rows=require_train_only(data,plan,contract,plan.train)
    from .dataset import Role
    eligible=tuple(i for i,r in enumerate(data.roles) if r in (Role.FEATURE,Role.TARGET,Role.TIME))
    train=Dataset(tuple(data.columns[i] for i in eligible),
                  tuple(tuple(r[i] for i in eligible) for r in rows),
                  tuple(data.roles[i] for i in eligible))
    def seal(part,indices,key):
        aad=canonical_json({'purpose':'xtrust.partition.v1','partition':part,'dataset':data.version_hash,
                            'contract':contract.contract_hash,'split':plan.split_hash})
        raw=canonical_json({'columns':data.columns,'indices':indices,'rows':[data.rows[i] for i in indices]})
        nonce=os.urandom(12)
        return HoldoutEnvelope(digest(aad),nonce,AESGCM(key).encrypt(nonce,raw,aad))
    val=seal('validation',plan.validation,validation_key)
    test=seal('test',plan.test,test_key)
    manifest=canonical_json({'format':'xtrust.partition.manifest.v1','dataset':data.version_hash,
                             'contract':contract.contract_hash,'split':plan.split_hash,
                             'train':train.version_hash,'train_rows':len(train.rows),
                             'validation':{'binding':val.binding,'ciphertext_sha256':digest(val.nonce+val.ciphertext),'rows':len(plan.validation)},
                             'test':{'binding':test.binding,'ciphertext_sha256':digest(test.nonce+test.ciphertext),'rows':len(plan.test)},
                             'authorization':False})
    return PartitionPackage(train,val,test,manifest,digest(manifest))
