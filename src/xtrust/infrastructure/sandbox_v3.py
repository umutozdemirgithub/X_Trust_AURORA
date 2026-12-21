"""Native frozen worker synthetic probe preparation, no release authorization."""
import json,secrets
from pathlib import Path
from xml.etree import ElementTree as ET
from .sandbox_staging import stage_probe
from .sandbox_launcher import _plain,_bounded_read,prepare_observation_config
from .sandbox_config import _folder
from .isolation_evidence import _unique
from xtrust.domain.artifacts import canonical_json,digest

def _runtime_manifest(runtime):
    runtime=Path(runtime).absolute()
    if runtime.name!='X_TRUST_AURORA' or runtime.parent.name!='dist':raise ValueError('Expected dedicated frozen build directory')
    for p in (runtime,*runtime.parents):_plain(p,True)
    files=[];total=0;entries=0
    # Recurse only verified ordinary entries; reject reparse directories and hardlinked files.
    pending=[runtime]
    while pending:
        folder=pending.pop()
        for p in sorted(folder.iterdir()):
            entries+=1
            if entries>30000:raise ValueError('Runtime file budget')
            info=p.lstat()
            if p.is_dir():
                _plain(p,True);pending.append(p);continue
            _plain(p,False)
            if info.st_nlink!=1 or info.st_size>256_000_000:raise ValueError('Runtime file invalid')
            total+=info.st_size
            if total>3_000_000_000:raise ValueError('Runtime byte budget')
            files.append({'path':p.relative_to(runtime).as_posix(),'sha256':digest(_bounded_read(p,256_000_000)),'bytes':info.st_size})
    files.sort(key=lambda item:item['path'])
    if not any(f['path']=='X_TRUST_AURORA.exe' for f in files):raise ValueError('Missing executable')
    return files

def prepare(parent,evidence,runtime,expected_exe):
    evidence=Path(evidence).absolute();runtime=Path(runtime).absolute();parent=Path(parent).absolute()
    for p in (evidence,parent,*parent.parents):_plain(p,True)
    if any(evidence.iterdir()):raise ValueError('Use empty evidence directory')
    manifest=_runtime_manifest(runtime)
    exe=next(f for f in manifest if f['path']=='X_TRUST_AURORA.exe')
    if exe['sha256']!=expected_exe:raise ValueError('EXE hash mismatch')
    nonce=secrets.token_hex(16);raw=('XTRUST SYNTHETIC V3 '+nonce).encode('ascii')
    stage=stage_probe(parent,raw)
    script="$ErrorActionPreference='Stop'; $exe='C:\\XTrustRuntime\\X_TRUST_AURORA.exe'; $p=Start-Process -FilePath $exe -ArgumentList '--sandbox-worker-probe' -PassThru; if (!$p.WaitForExit(90000)) {$p.Kill(); throw 'Worker timeout'}; if ($p.ExitCode -ne 0) {throw 'Worker failed'}"
    xml=ET.fromstring(prepare_observation_config(stage,script))
    # Dedicated third read-only runtime mapping; never map repository, venv or project store.
    source=_folder(str(runtime))
    if any(source==_folder(str(p)) or source in _folder(str(p)).parents or _folder(str(p)) in source.parents for p in (stage/'input',stage/'output')):
        raise ValueError('Runtime overlap')
    mapping=ET.SubElement(xml.find('MappedFolders'),'MappedFolder')
    for k,v in (('HostFolder',str(source)),('SandboxFolder',r'C:\XTrustRuntime'),('ReadOnly','true')):ET.SubElement(mapping,k).text=v
    config=stage.with_suffix('.wsb');config_bytes=ET.tostring(xml,encoding='utf-8',xml_declaration=True)
    with config.open('xb') as f:f.write(config_bytes)
    mraw=canonical_json(manifest)
    control={'stage':str(stage),'runtime':str(runtime),'config':str(config),'nonce':nonce,
             'input_sha256':digest(raw),'runtime_manifest_sha256':digest(mraw),'config_sha256':digest(config_bytes),'exe_sha256':expected_exe}
    (evidence/'runtime-manifest.json').write_bytes(mraw)
    (evidence/'host-control.json').write_bytes(canonical_json(control))
    return control

def review(raw,control):
    if type(raw) is not bytes or not 0<len(raw)<=65536:raise ValueError('Worker receipt budget')
    obj=json.loads(raw,object_pairs_hook=_unique)
    if type(obj) is not dict or set(obj)!={'schema','purpose','nonce','input_sha256','result','profile','scientific_access','native_isolation_verified'} or obj['schema']!=3 or obj['purpose']!='SYNTHETIC_ONLY' or obj['nonce']!=control['nonce'] or obj['input_sha256']!=control['input_sha256'] or obj['scientific_access']!='BLOCKED' or obj['native_isolation_verified'] is not False:
        raise ValueError('Worker receipt binding')
    r=obj['result'];p=r['payload']
    if digest(canonical_json(p))!=r['sha256'] or p['scope']!='TRAIN_CAPSULE_INTERNAL' or p['method']!='summary' or p['columns']!=['x'] or p['train_rows']!=60 or p['result']['median']!=29.5:
        raise ValueError('Worker scientific result mismatch')
    from xtrust.application.sandbox_worker_probe import probe_capsule
    expected_raw,expected_sha=probe_capsule()
    expected=json.loads(expected_raw)
    if p['capsule_sha256']!=expected_sha or any(p[k]!=expected[k] for k in ('dataset_hash','contract_hash','split_hash')):
        raise ValueError('Capsule provenance mismatch')
    from xtrust.domain.train_capsule import analyze_capsule
    expected_result=analyze_capsule(expected_raw,expected_sha,method='summary',columns=['x'])
    if canonical_json(r)!=canonical_json(expected_result):
        raise ValueError('Full synthetic result mismatch')
    q=obj['profile']
    if q.get('windows_job_assigned') is not True or type(q.get('peak_sampled_rss_bytes')) is not int or q['peak_sampled_rss_bytes']<=0:
        raise ValueError('Windows job observation absent')
    return {'status':'REVIEW_REQUIRED','scientific_worker_observation':'PASS','raw_sha256':digest(raw),'native_isolation_verified':False,
            'scientific_access':'BLOCKED','note':'Fixed synthetic computation and contained-process report only. No independent OS/token/network/cleanup attestation.'}

def collect(evidence):
    evidence=Path(evidence).absolute()
    c=json.loads(_bounded_read(evidence/'host-control.json',8192),object_pairs_hook=_unique)
    if type(c) is not dict or set(c)!={'stage','runtime','config','nonce','input_sha256','runtime_manifest_sha256','config_sha256','exe_sha256'}:raise ValueError('Invalid host control')
    stage=Path(c['stage']).absolute();runtime=Path(c['runtime']).absolute();config=Path(c['config']).absolute()
    if not stage.name.startswith('xtrust-probe-') or config!=stage.with_suffix('.wsb'):raise ValueError('Unexpected stage')
    for p in (stage,stage/'input',stage/'output',*stage.parents):_plain(p,True)
    if {p.name for p in (stage/'output').iterdir()}!={'worker-v3.json'}:raise ValueError('Unexpected output')
    if digest(_bounded_read(stage/'input'/'probe.bin',128))!=c['input_sha256'] or digest(_bounded_read(config,65536))!=c['config_sha256']:
        raise ValueError('Stage changed')
    if digest(_bounded_read(evidence/'runtime-manifest.json',8_000_000))!=c['runtime_manifest_sha256'] or digest(canonical_json(_runtime_manifest(runtime)))!=c['runtime_manifest_sha256']:
        raise ValueError('Runtime changed')
    raw=_bounded_read(stage/'output'/'worker-v3.json',65536)
    result=review(raw,c)
    (evidence/'guest-worker-v3.json').write_bytes(raw)
    (evidence/'ISOLATION_V3_REVIEW.json').write_bytes(canonical_json(result))
    return result
