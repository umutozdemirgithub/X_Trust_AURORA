"""Synthetic-only host preparation/collection. Untrusted guest evidence, no authorization."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import tempfile
from .sandbox_staging import stage_probe
from .sandbox_launcher import _bounded_read,_plain,prepare_observation_config
from .isolation_evidence import _unique
from xtrust.domain.artifacts import canonical_json,digest

BOOL_FIELDS=('input_write_denied','unmapped_canary_read_denied','unmapped_canary_write_denied','child_canary_read_denied','guest_admin')
KEYS={'schema','purpose','nonce','input_sha256','default_route_count','guest_identity','scientific_access',*BOOL_FIELDS}

def prepare(parent,evidence,guest_script):
    parent=Path(parent).absolute(); evidence=Path(evidence).absolute()
    for p in (parent,*parent.parents): _plain(p,True)
    _plain(evidence,True)
    if any(evidence.iterdir()): raise ValueError('Use empty dedicated evidence folder')
    nonce=secrets.token_hex(16)
    content=('XTRUST SYNTHETIC V2 '+nonce).encode()
    stage=stage_probe(parent,content)
    outside=Path(tempfile.mkdtemp(prefix='xtrust-unmapped-',dir=parent))
    canary=outside/'canary.bin'
    canary.write_bytes(secrets.token_bytes(32))
    template=Path(guest_script).read_text(encoding='utf-8-sig')
    if template.count('@@NONCE@@')!=1 or template.count('@@CANARY@@')!=1: raise ValueError('Guest template mismatch')
    script=template.replace('@@NONCE@@',nonce).replace('@@CANARY@@',str(canary).replace("'","''"))
    xml=prepare_observation_config(stage,script)
    config=stage.with_suffix('.wsb')
    with config.open('xb') as stream: stream.write(xml)
    # Manifest stored outside sandbox mapping; not an authenticated attestation.
    control={'stage':str(stage),'canary':str(canary),'config':str(config),'nonce':nonce,
             'input_sha256':digest(content),'canary_sha256':digest(canary.read_bytes()),'config_sha256':digest(xml)}
    (evidence/'host-control.json').write_bytes(canonical_json(control))
    return control

def decode(raw,nonce,expected_input):
    if type(raw) is not bytes or not 0<len(raw)<=8192: raise ValueError('Observation size')
    report=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_unique)
    if type(report) is not dict or set(report)!=KEYS or type(report['schema']) is not int or report['schema']!=2 or report['purpose']!='SYNTHETIC_ONLY' or report['nonce']!=nonce or report['scientific_access']!='BLOCKED':
        raise ValueError('Observation mismatch')
    if report['input_sha256'] not in (None,expected_input): raise ValueError('Unexpected input digest')
    if any(report[k] is not None and type(report[k]) is not bool for k in BOOL_FIELDS): raise ValueError('Invalid observation type')
    n=report['default_route_count']
    if n is not None and (type(n) is not int or not 0<=n<=1024): raise ValueError('Routing observation invalid')
    if type(report['guest_identity']) is not str or not 1<=len(report['guest_identity'])<=256: raise ValueError('Identity invalid')
    return report

def collect(evidence):
    evidence=Path(evidence).absolute()
    control=json.loads(_bounded_read(evidence/'host-control.json',8192),object_pairs_hook=_unique)
    stage=Path(control['stage']).absolute(); canary=Path(control['canary']).absolute(); config=Path(control['config']).absolute()
    # Only generated, dedicated sibling directories and fixed filenames.
    if not stage.name.startswith('xtrust-probe-') or not canary.parent.name.startswith('xtrust-unmapped-') or canary.name!='canary.bin' or stage.parent!=canary.parent.parent or config!=stage.with_suffix('.wsb'):
        raise ValueError('Unexpected staging path')
    for p in (stage,stage/'input',stage/'output',canary.parent,*stage.parents): _plain(p,True)
    if {p.name for p in (stage/'output').iterdir()}!={'observation-v2.json'}: raise ValueError('Unexpected output')
    raw=_bounded_read(stage/'output'/'observation-v2.json',8192)
    report=decode(raw,control['nonce'],control['input_sha256'])
    input_ok=digest(_bounded_read(stage/'input'/'probe.bin',65536))==control['input_sha256']
    canary_ok=digest(_bounded_read(canary,65536))==control['canary_sha256']
    config_ok=digest(_bounded_read(config,65536))==control['config_sha256']
    observed={'approved_input_read':report['input_sha256']==control['input_sha256'],
              'approved_output_write':True,'input_write_denied':report['input_write_denied'],
              'specific_unmapped_canary_read_denied':report['unmapped_canary_read_denied'],
              'specific_unmapped_canary_write_denied':report['unmapped_canary_write_denied'],
              'specific_child_canary_read_denied':report['child_canary_read_denied'],
              'input_unchanged':input_ok,'canary_unchanged':canary_ok,'config_unchanged':config_ok}
    # No inference of unrestricted OS properties from a single guest observation.
    required=all(v is True for v in observed.values())
    result={'status':'REVIEW_REQUIRED' if required else 'BLOCKED','scientific_access':'BLOCKED',
            'native_isolation_verified':False,'observations':observed,
            'default_route_count':report['default_route_count'],'guest_admin':report['guest_admin'],
            'network_denied':'NOT QUALIFIED','token_restricted':'NOT QUALIFIED','child_escape_denied':'NOT QUALIFIED',
            'cancel_cleanup':'NOT QUALIFIED','raw_sha256':digest(raw),
            'note':'Specific canary observations only. Independent termination, ACL and general isolation review still required.'}
    for name,payload in [('guest-observation-v2.json',raw),('ISOLATION_V2_REVIEW.json',canonical_json(result))]:
        with (evidence/name).open('xb') as stream: stream.write(payload)
    return result
