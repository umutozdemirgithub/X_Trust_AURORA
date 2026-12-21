"""Bounded metadata operations; no external connector IO or production authority."""
from collections import deque
from .artifacts import canonical_json,digest
from .gates import valid_hash

def trace_lineage(edges, root, *, direction='downstream'):
    if not valid_hash(root) or direction not in ('downstream','upstream') or len(edges)>10000:
        raise ValueError('Invalid lineage query')
    graph={}
    for edge in edges:
        if not isinstance(edge,(tuple,list)) or len(edge)!=2 or any(not valid_hash(v) for v in edge):
            raise ValueError('Invalid lineage edge')
        a,b=edge if direction=='downstream' else edge[::-1]
        graph.setdefault(a,set()).add(b)
    seen={root}; queue=deque([root]); links=set()
    while queue:
        a=queue.popleft()
        for b in sorted(graph.get(a,())):
            links.add((a,b))
            if b not in seen: seen.add(b);queue.append(b)
    return {'root':root,'direction':direction,'reachable':sorted(seen-{root}),'edges':sorted(links)}

def bind_run(dataset_hash,contract_hash,split_hash,parameters):
    if not all(valid_hash(x) for x in (dataset_hash,contract_hash,split_hash)) or type(parameters) is not dict:
        raise ValueError('Invalid run binding')
    raw=canonical_json(parameters)
    if len(raw)>65536: raise ValueError('Parameter budget')
    payload={'dataset':dataset_hash,'contract':contract_hash,'split':split_hash,'parameters_sha256':digest(raw)}
    return {'binding':payload,'sha256':digest(canonical_json(payload)),'authorization':False}

def search_cards(cards, query, *, limit=50):
    if type(query) is not str or not query.strip() or len(query)>256 or type(limit) is not int or not 1<=limit<=100 or len(cards)>10000:
        raise ValueError('Invalid catalog query')
    terms=query.casefold().split(); results=[]
    for card in cards:
        if type(card) is not dict or set(card)!={'id','name','tags'} or not valid_hash(card['id']) or type(card['name']) is not str or type(card['tags']) not in (list,tuple) or any(type(t) is not str for t in card['tags']):
            raise ValueError('Invalid catalog card')
        hay=' '.join([card['name'],*card['tags']]).casefold()
        score=sum(term in hay for term in terms)
        if score==len(terms): results.append({'id':card['id'],'score':score})
    return sorted(results,key=lambda r:(-r['score'],r['id']))[:limit]
