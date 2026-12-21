"""Deterministic split plan construction. Plans never constitute gate evidence."""
from collections import defaultdict
import random
import math
from .dataset import Role
from .dataset_contract import bind_contract, plan_split

def generate_split(data, kinds, *, method='random', validation=.2, test=.2, seed=42):
    if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<x<1 for x in (validation,test)) or validation+test>=1:
        raise ValueError('Invalid split fractions')
    if type(seed) is not int or not 0<=seed<2**64:
        raise ValueError('Invalid seed')
    contract=bind_contract(data,kinds)
    rng=random.Random(seed)
    n=len(data.rows)
    def partition(items):
        if len(items)<3: raise ValueError('Each stratum needs at least three units')
        v=max(1,round(len(items)*validation)); t=max(1,round(len(items)*test))
        if v+t>=len(items): raise ValueError('Insufficient units for fractions')
        return items[:len(items)-v-t],items[len(items)-v-t:len(items)-t],items[len(items)-t:]
    if method=='random':
        order=list(range(n)); rng.shuffle(order)
        parts=partition(order)
    elif method in ('stratified','group'):
        role=Role.TARGET if method=='stratified' else Role.GROUP
        if data.roles.count(role)!=1: raise ValueError('Exactly one stratification/group column required')
        col=data.roles.index(role); buckets=defaultdict(list)
        for i,row in enumerate(data.rows):
            if row[col] is None: raise ValueError('Missing stratum/group')
            buckets[(type(row[col]).__name__,row[col])].append(i)
        parts=[[],[],[]]
        if method=='stratified':
            if len(buckets)<2: raise ValueError('At least two strata required')
            for indices in buckets.values():
                rng.shuffle(indices)
                for p,items in zip(parts,partition(indices)): p.extend(items)
        else:
            groups=list(buckets.values()); rng.shuffle(groups)
            for p,group_list in zip(parts,partition(groups)):
                for group in group_list: p.extend(group)
    elif method in ('temporal','rolling'):
        if data.roles.count(Role.TIME)!=1: raise ValueError('Exactly one time column required')
        col=data.roles.index(Role.TIME)
        if any(type(r[col]) not in (int,float) for r in data.rows):
            raise ValueError('Normalize timestamps to numeric UTC before planning')
        if any(a[col]>b[col] for a,b in zip(data.rows,data.rows[1:])):
            raise ValueError('Sort the dataset chronologically before planning')
        groups=[]
        for i,row in enumerate(data.rows):
            if not groups or data.rows[groups[-1][0]][col]!=row[col]: groups.append([])
            groups[-1].append(i)
        parts=[[i for g in p for i in g] for p in partition(groups)]
    else: raise ValueError('Unknown split method')
    return plan_split(data,contract,*parts,method=method,seed=seed)
