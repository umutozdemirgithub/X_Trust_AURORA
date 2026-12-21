"""Bounded synthetic catalog and diagnostic kernels, not authorization."""
import hashlib
import json
from collections import deque


def catalog_search(cards, query):
    if not isinstance(query,str) or not query.strip() or len(cards)>1000:
        raise ValueError('Invalid catalog query')
    terms=query.casefold().split()
    return [c['id'] for c in cards if all(t in (' '.join([c['name'], *c['tags']])).casefold() for t in terms)]


def readiness(rows):
    if not rows or not rows[0] or any(set(r)!=set(rows[0]) for r in rows):
        raise ValueError('Nonempty rectangular records required')
    missing=sum(v is None for r in rows for v in r.values())
    return {'cells':len(rows)*len(rows[0]), 'missing':missing, 'status':'REVIEW' if missing else 'NO_NULLS_OBSERVED'}


def source_fingerprint(source, payload):
    if source!='synthetic' or not isinstance(payload,bytes) or len(payload)>1048576:
        raise ValueError('Only bounded synthetic bytes allowed')
    return {'source':source,'bytes':len(payload),'sha256':hashlib.sha256(payload).hexdigest()}


def queue_simulation(ids):
    if len(ids)>1000 or len(set(ids))!=len(ids) or any(not isinstance(i,str) or not i for i in ids):
        raise ValueError('Invalid job IDs')
    q=deque(ids); events=[]
    while q:
        i=q.popleft(); events.extend([{'job':i,'state':'QUEUED'},{'job':i,'state':'RUNNING'},{'job':i,'state':'SIMULATED'}])
    return events


def event_summary(events):
    counts={}
    for e in events:
        state=e['state']; counts[state]=counts.get(state,0)+1
    return counts


def advisor_health():
    from .closure_inventory import coverage_inventory
    rows=coverage_inventory()
    return {'tabs':len(rows),'mapped':sum(bool(r['demonstrations']) for r in rows),'production_blocked':all(r['production_access']=='BLOCKED' for r in rows)}

METHODS=('Catalog search','Readiness audit','Source fingerprint','Queue simulation','Event summary','Advisor health')

def preview(method):
    calls={'Catalog search':lambda:catalog_search([{'id':'a','name':'Solar data','tags':['energy']}],'solar energy'), 'Readiness audit':lambda:readiness([{'x':1},{'x':None}]), 'Source fingerprint':lambda:source_fingerprint('synthetic',b'x,y\n1,2'), 'Queue simulation':lambda:queue_simulation(['a','b']), 'Event summary':lambda:event_summary(queue_simulation(['a'])), 'Advisor health':advisor_health}
    return {'method':method,'result':json.dumps(calls[method](),sort_keys=True),'note':'Synthetic demonstration; no production authorization'}
