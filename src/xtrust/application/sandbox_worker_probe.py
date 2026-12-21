"""Fixed, disposable scientific subprocess probe. Never loads user data."""
import json,re
from pathlib import Path
from xtrust.domain.dataset import Dataset,Role
from xtrust.domain.schema import Kind
from xtrust.domain.split_generation import generate_split
from xtrust.domain.train_capsule import create_capsule
from xtrust.domain.artifacts import canonical_json,digest

def probe_capsule():
    data=Dataset(('x','y','time','private'),tuple((i,i*2,i,'synthetic-'+str(i)) for i in range(100)),(Role.FEATURE,Role.TARGET,Role.TIME,Role.SENSITIVE))
    kinds=(Kind.INTEGER,Kind.INTEGER,Kind.INTEGER,Kind.TEXT)
    plan=generate_split(data,kinds,method='temporal')
    return create_capsule(data,kinds,plan)

def run_probe(input_bytes):
    if type(input_bytes) is not bytes or not re.fullmatch(rb'XTRUST SYNTHETIC V3 [0-9a-f]{32}',input_bytes):
        raise ValueError('Expected exact synthetic probe')
    from .projected_worker import ProjectedJobQueue
    raw,sha=probe_capsule()
    queue=ProjectedJobQueue()
    try:
        key=queue._submit(raw,sha,'summary',['x'])
        done=queue.wait(key,60)
        if done['state']!='COMPLETED':raise RuntimeError('Synthetic worker failed')
        result=done['result'];payload=result['payload']
        if payload['train_rows']!=60 or payload['result']['median']!=29.5:raise RuntimeError('Scientific result mismatch')
        return {'schema':3,'purpose':'SYNTHETIC_ONLY','nonce':input_bytes[-32:].decode('ascii'),'input_sha256':digest(input_bytes),
                'result':result,'profile':done['profile'],'scientific_access':'BLOCKED','native_isolation_verified':False}
    finally:queue.close()

def main():
    # No paths supplied by caller; fixed guest mapping and exact nonce input.
    from xtrust.infrastructure.sandbox_launcher import _bounded_read
    data=_bounded_read(Path(r'C:\XTrustInput\probe.bin'),128)
    result=run_probe(data)
    with Path(r'C:\XTrustOutput\worker-v3.json').open('xb') as fd:fd.write(canonical_json(result))
    return 0
