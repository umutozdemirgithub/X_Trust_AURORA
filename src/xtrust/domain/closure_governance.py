"""Bounded governance helpers. No authorization or external IO."""
import re
from collections import Counter
from .artifacts import canonical_json, digest

def roles(columns, target, features, entities=()):
    cols=set(columns); f=set(features); e=set(entities)
    if len(cols)!=len(columns) or len(f)!=len(features) or len(e)!=len(entities) or target not in cols or not f or not (f|e)<=cols or target in f|e or f&e:
        raise ValueError('Invalid or overlapping roles')
    return {'target':target,'features':sorted(f),'entities':sorted(e),'unused':sorted(cols-f-e-{target})}

def pii_flags(rows):
    if len(rows)>10000: raise ValueError('Budget exceeded')
    counts=Counter()
    for row in rows:
        for key,value in row.items():
            if isinstance(value,str) and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value): counts[key]+=1
    return dict(counts)

def redact(rows, columns):
    return [{k:('[REDACTED]' if k in columns else v) for k,v in row.items()} for row in rows]

def lineage(edges, source):
    if len(edges)>10000: raise ValueError('Budget exceeded')
    seen={source}; pending=[source]
    while pending:
        node=pending.pop()
        for a,b in edges:
            if a==node and b not in seen: seen.add(b); pending.append(b)
    return sorted(seen-{source})

def binding(snapshot, config):
    if not re.fullmatch(r'[0-9a-f]{64}',snapshot): raise ValueError('Invalid digest')
    return digest(canonical_json({'snapshot':snapshot,'config':config}))

def consent(metadata):
    return {'metadata_complete':all(isinstance(metadata.get(k),str) and metadata[k].strip() for k in ('license','purpose','source')), 'authorization':False}

METHODS=('Role mapping','Email pattern audit','Column redaction','Impact traversal','Run fingerprint','Consent metadata')
def preview(method):
    rows=[{'email':'demo@example.invalid','x':1}]
    actions={'Role mapping':lambda:roles(['x','y'],'y',['x']), 'Email pattern audit':lambda:pii_flags(rows),'Column redaction':lambda:redact(rows,['email']), 'Impact traversal':lambda:lineage([('source','clean'),('clean','model')],'source'),'Run fingerprint':lambda:binding('a'*64,{'seed':42}),'Consent metadata':lambda:consent({'license':'synthetic','purpose':'demo','source':'fixture'})}
    if method not in actions: raise ValueError('Unknown method')
    return {'method':method,'result':str(actions[method]()),'note':'Synthetic only; no privacy or authorization guarantee'}
