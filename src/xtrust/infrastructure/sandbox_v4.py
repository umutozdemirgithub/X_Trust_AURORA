"""Combined bounded scientific transport and specific host/guest observations.
No production authorization; receipt integrity is not OS attestation.
"""
import json,secrets,tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.application.sandbox_science import acceptance_packet,validate_response,MAX_RECEIPT
from .sandbox_launcher import _plain,_bounded_read,prepare_observation_config
from .sandbox_staging import stage_probe
from .sandbox_config import _folder
from .sandbox_v3 import _runtime_manifest
from .sandbox_v2 import decode,KEYS
from .isolation_evidence import _unique

FIELDS={'stage','runtime','config','canary','nonce','input_sha256','canary_sha256','config_sha256','runtime_manifest_sha256','exe_sha256'}

def prepare(parent,evidence,runtime,expected_exe):
    parent,evidence,runtime=map(lambda p:Path(p).absolute(),(parent,evidence,runtime))
    for p in (parent,evidence,*parent.parents):_plain(p,True)
    if any(evidence.iterdir()):raise ValueError('Dedicated empty evidence directory')
    manifest=_runtime_manifest(runtime)
    if next(f['sha256'] for f in manifest if f['path']=='X_TRUST_AURORA.exe')!=expected_exe:raise ValueError('EXE hash')
    nonce=secrets.token_hex(16);packet=acceptance_packet(nonce)
    stage=stage_probe(parent,packet)
    outside=Path(tempfile.mkdtemp(prefix='xtrust-unmapped-',dir=parent))
    canary=outside/'canary.bin';canary.write_bytes(secrets.token_bytes(32))
    template=Path(__file__).resolve().parents[3]/'packaging'/'observe_s002_guest_v4.ps1'
    script=template.read_text(encoding='utf-8-sig')
    if script.count('@@NONCE@@')!=1 or script.count('@@CANARY@@')!=1:raise ValueError('Guest template')
    script=script.replace('@@NONCE@@',nonce).replace('@@CANARY@@',str(canary).replace("'","''"))
    xml=ET.fromstring(prepare_observation_config(stage,script))
    source=_folder(str(runtime))
    for f in (stage/'input',stage/'output',canary.parent):
        target=_folder(str(f))
        if source==target or source in target.parents or target in source.parents:raise ValueError('Runtime overlap')
    mapping=ET.SubElement(xml.find('MappedFolders'),'MappedFolder')
    for k,v in (('HostFolder',str(source)),('SandboxFolder',r'C:\XTrustRuntime'),('ReadOnly','true')):ET.SubElement(mapping,k).text=v
    config=stage.with_suffix('.wsb')
    data=ET.tostring(xml,encoding='utf-8',xml_declaration=True)
    with config.open('xb') as f:f.write(data)
    mraw=canonical_json(manifest)
    control={'stage':str(stage),'runtime':str(runtime),'canary':str(canary),'config':str(config),'nonce':nonce,
             'input_sha256':digest(packet),'canary_sha256':digest(canary.read_bytes()),'config_sha256':digest(data),
             'runtime_manifest_sha256':digest(mraw),'exe_sha256':expected_exe}
    (evidence/'host-control.json').write_bytes(canonical_json(control));(evidence/'runtime-manifest.json').write_bytes(mraw)
    return control

def review(packet,guest,worker,control,host_sid):
    if type(guest) is not bytes or not 0<len(guest)<=8192:raise ValueError('Guest receipt size')
    g=json.loads(guest.decode('utf-8-sig'),object_pairs_hook=_unique)
    extras={'runtime_write_denied','guest_sid','exe_sha256'}
    if type(g) is not dict or set(g)!=KEYS|extras or type(g['schema']) is not int or g['schema']!=4:raise ValueError('Guest contract')
    legacy={k:g[k] for k in KEYS};legacy['schema']=2
    decode(canonical_json(legacy),control['nonce'],control['input_sha256'])
    if g['runtime_write_denied'] is not None and type(g['runtime_write_denied']) is not bool:raise ValueError('Runtime write observation')
    import re
    for sid in (g['guest_sid'],host_sid):
        if type(sid) is not str or not re.fullmatch(r'S-1-(?:[0-9]+-)*[0-9]+',sid) or len(sid)>256:raise ValueError('SID observation')
    if g['exe_sha256']!=control['exe_sha256']:raise ValueError('Guest runtime identity')
    if digest(packet)!=control['input_sha256'] or packet!=acceptance_packet(control['nonce']):raise ValueError('Acceptance packet mismatch')
    w=validate_response(packet,worker)
    # Independent numerical replay on the known synthetic input only.
    from xtrust.application.sandbox_science import parse_packet
    from xtrust.domain.capsule_cv import evaluate
    req=parse_packet(packet)
    expected=evaluate(req['capsule'].encode(),req['capsule_sha256'],req['options'])
    a,b=w['result']['payload'],expected['payload']
    if set(a)!=set(b) or any(a[k]!=b[k] for k in a if k!='scores'):raise ValueError('CV result contract')
    import math
    for x,y in zip(a['scores'],b['scores']):
        if x['model']!=y['model']:raise ValueError('CV model mismatch')
        for f,h in zip(x['fold_scores'],y['fold_scores']):
            if any(not math.isclose(f[k],h[k],rel_tol=1e-8,abs_tol=1e-8) for k in f):raise ValueError('CV numerical replay mismatch')
    obs={k:g[k] for k in ('input_write_denied','unmapped_canary_read_denied','unmapped_canary_write_denied','child_canary_read_denied','runtime_write_denied')}
    obs.update(approved_input_read=g['input_sha256']==control['input_sha256'],approved_output_write=True,
               separate_guest_sid=g['guest_sid']!=host_sid,zero_default_routes=g['default_route_count']==0,
               contained_cv_observed=w['profile']['windows_job_assigned'])
    return {'status':'REVIEW_REQUIRED' if all(v is True for v in obs.values()) else 'BLOCKED',
            'observations':obs,'guest_admin':g['guest_admin'],'default_route_count':g['default_route_count'],
            'guest_sha256':digest(guest),'worker_sha256':digest(worker),'cv_numerical_replay':'PASS',
            'native_isolation_verified':False,'scientific_access':'BLOCKED',
            'network_denied':'NOT QUALIFIED','token_restricted':'NOT QUALIFIED',
            'child_escape_denied':'NOT QUALIFIED','cancel_cleanup':'NOT QUALIFIED'}

def collect(evidence,host_sid):
    evidence=Path(evidence).absolute()
    c=json.loads(_bounded_read(evidence/'host-control.json',8192),object_pairs_hook=_unique)
    if type(c) is not dict or set(c)!=FIELDS:raise ValueError('Host control fields')
    stage,runtime,config,canary=map(lambda k:Path(c[k]).absolute(),('stage','runtime','config','canary'))
    if not stage.name.startswith('xtrust-probe-') or config!=stage.with_suffix('.wsb') or not canary.parent.name.startswith('xtrust-unmapped-') or canary.name!='canary.bin' or stage.parent!=canary.parent.parent:raise ValueError('Stage paths')
    for p in (stage,stage/'input',stage/'output',canary.parent,*stage.parents):_plain(p,True)
    if {p.name for p in (stage/'output').iterdir()}!={'worker-v4.json','observation-v4.json'}:raise ValueError('Guest output set')
    packet=_bounded_read(stage/'input'/'probe.bin',65536)
    if digest(_bounded_read(canary,65536))!=c['canary_sha256'] or digest(_bounded_read(config,65536))!=c['config_sha256'] or digest(_bounded_read(evidence/'runtime-manifest.json',8000000))!=c['runtime_manifest_sha256'] or digest(canonical_json(_runtime_manifest(runtime)))!=c['runtime_manifest_sha256']:raise ValueError('Host state changed')
    guest=_bounded_read(stage/'output'/'observation-v4.json',8192)
    worker=_bounded_read(stage/'output'/'worker-v4.json',MAX_RECEIPT)
    result=review(packet,guest,worker,c,host_sid)
    for name,raw in (('guest-observation-v4.json',guest),('guest-worker-v4.json',worker),('ISOLATION_V4_REVIEW.json',canonical_json(result))):
        with (evidence/name).open('xb') as f:f.write(raw)
    return result
