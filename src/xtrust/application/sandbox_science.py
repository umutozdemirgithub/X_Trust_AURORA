"""Bounded fixed-operation Sandbox request/receipt protocol.

Internal evaluator is data-independent. The frozen entry point accepts only a
reconstructed synthetic acceptance request, never arbitrary user data, until
the independent OS qualification and production authorization exist.
"""
import json,re
from pathlib import Path
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.domain.train_capsule import decode_capsule
from xtrust.domain.engine_inventory import ALL_METHODS
from xtrust.infrastructure.isolation_evidence import _unique

MAX_PACKET=16_100_000
MAX_RECEIPT=8_100_000

def request_packet(raw,sha,method,columns,options,nonce):
    if type(nonce) is not str or not re.fullmatch(r'[0-9a-f]{32}',nonce):raise ValueError('Nonce')
    decode_capsule(raw,sha)
    packet=canonical_json({'schema':1,'nonce':nonce,'capsule':raw.decode(),'capsule_sha256':sha,
                          'method':method,'columns':columns,'options':options})
    parse_packet(packet)
    return packet

def parse_packet(packet):
    if type(packet) is not bytes or not 0<len(packet)<=MAX_PACKET:raise ValueError('Request size')
    obj=json.loads(packet,object_pairs_hook=_unique)
    if type(obj) is not dict or set(obj)!={'schema','nonce','capsule','capsule_sha256','method','columns','options'} or type(obj['schema']) is not int or obj['schema']!=1 or canonical_json(obj)!=packet:
        raise ValueError('Request contract')
    if type(obj['nonce']) is not str or not re.fullmatch(r'[0-9a-f]{32}',obj['nonce']):raise ValueError('Nonce')
    if type(obj['method']) is not str or obj['method'] not in ALL_METHODS|{'__cv_internal__','__validate__'}:raise ValueError('Method')
    if type(obj['capsule']) is not str or type(obj['columns']) is not list or any(type(c) is not str for c in obj['columns']) or len(obj['columns'])>256 or (obj['options'] is not None and type(obj['options']) is not dict):
        raise ValueError('Request fields')
    raw=obj['capsule'].encode()
    decode_capsule(raw,obj['capsule_sha256'])
    if obj['method']=='__cv_internal__':
        from xtrust.domain.capsule_cv import verify_request
        if obj['columns']:raise ValueError('CV columns')
        verify_request(raw,obj['capsule_sha256'],obj['options'])
    if obj['method']=='__validate__' and (obj['columns'] or obj['options'] not in (None,{})):
        raise ValueError('Validation options')
    return obj

def _execute(packet):
    from .projected_worker import ProjectedJobQueue
    req=parse_packet(packet)
    queue=ProjectedJobQueue()
    try:
        key=queue._submit(req['capsule'].encode(),req['capsule_sha256'],req['method'],req['columns'],req['options'])
        done=queue.wait(key,65)
        if done['state']!='COMPLETED':raise RuntimeError('Sandbox worker failed')
        result=canonical_json({'schema':1,'nonce':req['nonce'],'request_sha256':digest(packet),
                               'result':done['result'],'profile':done['profile'],
                               'production_access':'BLOCKED','native_isolation_verified':False})
        if len(result)>MAX_RECEIPT:raise ValueError('Response size')
        return result
    finally:queue.close()

def validate_response(packet,receipt):
    from .projected_worker import validate_result
    req=parse_packet(packet)
    if type(receipt) is not bytes or not 0<len(receipt)<=MAX_RECEIPT:raise ValueError('Response size')
    obj=json.loads(receipt,object_pairs_hook=_unique)
    if type(obj) is not dict or set(obj)!={'schema','nonce','request_sha256','result','profile','production_access','native_isolation_verified'} or type(obj['schema']) is not int or obj['schema']!=1 or canonical_json(obj)!=receipt or obj['nonce']!=req['nonce'] or obj['request_sha256']!=digest(packet) or obj['production_access']!='BLOCKED' or obj['native_isolation_verified'] is not False:
        raise ValueError('Receipt binding')
    validate_result(obj['result'],req['capsule'].encode(),req['capsule_sha256'],req['method'],req['columns'],req['options'])
    p=obj['profile']
    if type(p) is not dict or set(p)!={'peak_sampled_rss_bytes','sampled_cpu_seconds','elapsed_seconds','windows_job_assigned','note'} or type(p['windows_job_assigned']) is not bool or type(p['peak_sampled_rss_bytes']) is not int or not 0<p['peak_sampled_rss_bytes']<=1024**3:
        raise ValueError('Process profile')
    import math
    for k in ('sampled_cpu_seconds','elapsed_seconds'):
        if type(p[k]) not in (float,int) or not math.isfinite(p[k]) or not 0<=p[k]<=120:raise ValueError('Process timing')
    if type(p['note']) is not str or len(p['note'])>256:raise ValueError('Process note')
    return obj

def acceptance_packet(nonce):
    from xtrust.application.sandbox_worker_probe import probe_capsule
    from xtrust.domain.cv_preregistration import draft_protocol
    raw,sha=probe_capsule()
    protocol=draft_protocol(raw,sha,problem='regression',method='walk_forward',folds=3,metrics=['mae','rmse'],gap=1)
    return request_packet(raw,sha,'__cv_internal__',[],{'protocol':protocol,'models':['dummy','ridge']},nonce)

def run_acceptance(packet):
    req=parse_packet(packet)
    if packet!=acceptance_packet(req['nonce']):raise PermissionError('Only exact synthetic acceptance packet allowed')
    return _execute(packet)

def main():
    from xtrust.infrastructure.sandbox_launcher import _bounded_read
    packet=_bounded_read(Path(r'C:\XTrustInput\probe.bin'),MAX_PACKET)
    result=run_acceptance(packet)
    with Path(r'C:\XTrustOutput\worker-v4.json').open('xb') as out:out.write(result)
    return 0

def stage_scientific_request(*args,**kwargs):
    # No actual data may cross the host boundary pending qualification.
    from .execution_policy import ExecutionPolicy,Operation
    ExecutionPolicy().authorize(Operation.SCIENTIFIC)
    raise PermissionError('Production staging not implemented')
