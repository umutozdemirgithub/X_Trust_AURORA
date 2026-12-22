"""Causal, fold-scoped temporal features from explicitly authorized training rows.

No observations in a validation/test partition are eligible for history. Training
rows use strictly earlier training observations from their own group. This is
conservative for walk-forward forecasting: future covariates are never assumed
observable unless supplied as ordinary contemporaneous features by the caller.
"""
from __future__ import annotations
from collections import defaultdict
import math
import numpy as np

MAX_WINDOWS = 6
MAX_LAGS = 12
MAX_LOOKBACK = 512


def validate_temporal(spec):
    if type(spec) is not dict or set(spec) != {'features', 'lags', 'windows', 'horizon'}:
        raise ValueError('Temporal policy requires features, lags, windows and horizon')
    features, lags, windows, horizon = (spec[k] for k in ('features','lags','windows','horizon'))
    if type(features) is not list or not features or len(features) > 16 or any(type(v) is not str or not v for v in features) or len(set(features)) != len(features):
        raise ValueError('Invalid temporal feature identifiers')
    for arr, limit in ((lags, MAX_LAGS), (windows, MAX_WINDOWS)):
        if type(arr) is not list or not arr or len(arr) > limit or any(type(v) is not int or v < 1 or v > MAX_LOOKBACK for v in arr) or len(set(arr)) != len(arr):
            raise ValueError('Invalid temporal offsets')
    if type(horizon) is not int or not 1 <= horizon <= MAX_LOOKBACK:
        raise ValueError('Invalid forecast horizon')
    # Every newly generated value must be at least horizon observations behind
    # the prediction position; rolling statistics end at the same safe offset.
    if min(lags) < horizon:
        raise ValueError('Lag shorter than forecast horizon')
    return {'features':list(features),'lags':sorted(lags),'windows':sorted(windows),'horizon':horizon}


def _numeric(value):
    if value is None: return float('nan')
    if type(value) not in (float,int,np.float64,np.float32,np.int64,np.int32):
        raise ValueError('Temporal source feature is not numeric')
    x=float(value)
    if not math.isfinite(x): return float('nan')
    return x


def fold_temporal_matrix(matrix, *, train, evaluation, feature_names, spec,
                         times=None, groups=None):
    """Return train/evaluation matrices and newly numeric feature positions.

    Input indices refer to the train capsule's immutable row order. All history
    comes from `train`, never from `evaluation`; no fitted state is shared.
    Groups must be bound to authenticated capsule metadata when supplied.
    """
    policy=validate_temporal(spec)
    x=np.asarray(matrix, dtype=object)
    if x.ndim != 2 or x.shape[1] != len(feature_names): raise ValueError('Invalid source matrix')
    n=len(x)
    a,b=list(train),list(evaluation)
    if not a or not b or any(type(i) is not int or i < 0 or i >= n for i in a+b) or len(set(a+b)) != len(a)+len(b):
        raise ValueError('Fold boundary is invalid or overlapping')
    if len(set(feature_names)) != len(feature_names) or not set(policy['features']) <= set(feature_names):
        raise ValueError('Unknown temporal source')
    if times is None: raise ValueError('Verified temporal ordering required')
    if len(times)!=n or any(type(v) not in (float,int) or not math.isfinite(v) for v in times):
        raise ValueError('Invalid temporal timestamps')
    if groups is not None and len(groups) != n: raise ValueError('Invalid group contract')
    group=lambda i: groups[i] if groups is not None else '__all__'
    if len({(group(i),times[i]) for i in range(n)}) != n:
        raise ValueError('Ambiguous timestamp order within group')
    if any(max(times[i] for i in a if group(i)==g) >= min(times[i] for i in b if group(i)==g)
           for g in {group(i) for i in a} & {group(i) for i in b}):
        raise PermissionError('Validation/test observations must follow training history per group')
    cols=[feature_names.index(name) for name in policy['features']]
    names=[f'{name}__lag_{lag}' for name in policy['features'] for lag in policy['lags']]
    names += [f'{name}__rolling_{stat}_{window}_h{policy["horizon"]}' for name in policy['features']
              for window in policy['windows'] for stat in ('mean','median','std','min','max')]
    if set(names)&set(feature_names): raise ValueError('Generated feature name collision')
    histories=defaultdict(list)
    train_values={}
    horizon=policy['horizon']
    def derive(i, history):
        out=[]
        for col in cols:
            for lag in policy['lags']:
                out.append(_numeric(x[history[-lag],col]) if len(history)>=lag else float('nan'))
        for col in cols:
            for w in policy['windows']:
                # At time t with horizon h, latest observable training input is t-h.
                eligible=history[:len(history)-(horizon-1)] if len(history)>=horizon else []
                vals=np.array([_numeric(x[j,col]) for j in eligible[-w:]],dtype=float)
                vals=vals[np.isfinite(vals)]
                if len(eligible)<w or not len(vals): out.extend([float('nan')]*5)
                else: out.extend([float(np.mean(vals)),float(np.median(vals)),float(np.std(vals,ddof=0)),float(np.min(vals)),float(np.max(vals))])
        return out
    # Fold train is processed chronologically, independently within each group.
    for i in sorted(a,key=lambda k:times[k]):
        key=group(i)
        train_values[i]=derive(i,histories[key])
        histories[key].append(i)
    # Evaluation never feeds history, including successive validation samples.
    validation_values={i:derive(i,histories[group(i)]) for i in b}
    def assemble(ids,rows):
        originals=x[ids]
        engineered=np.array([rows[i] for i in ids],dtype=float)
        return np.column_stack((originals,engineered))
    return {'train':assemble(a,train_values), 'evaluation':assemble(b,validation_values),
            'feature_names':list(feature_names)+names,'new_numeric':list(range(len(feature_names),len(feature_names)+len(names))),
            'scope':'FOLD_TRAIN_HISTORY_ONLY','holdout_access':'BLOCKED','horizon':horizon}
