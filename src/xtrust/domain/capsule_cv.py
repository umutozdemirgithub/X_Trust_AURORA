"""Internal train-capsule CV evaluator. No G03 approval or holdout release.

The draft is reconstructed from the capsule before fit. All preprocessing is
inside the fold pipeline. Only aggregate scores and optional selection counts are returned; no model, labels,
predictions, holdout observations or fitted transformers are serialized.
"""
import math
import statistics
from .artifacts import canonical_json, digest
from .cv_preregistration import draft_protocol
from .preprocessing import pipeline_id
from .train_capsule import decode_capsule
from .schema import Kind

MODELS = {'regression': ('dummy', 'ridge', 'random_forest'),
          'classification': ('dummy', 'logistic', 'random_forest')}


def verify_request(raw, sha, options):
    if type(options) is not dict or set(options) != {'protocol', 'models'}:
        raise ValueError('CV request fields')
    protocol, models = options['protocol'], options['models']
    if type(protocol) is not dict or set(protocol) != {'payload', 'sha256'}:
        raise ValueError('Invalid protocol receipt')
    p = protocol['payload']
    if type(p) is not dict:
        raise ValueError('Invalid protocol payload')
    expected = draft_protocol(raw, sha, problem=p['problem'], method=p['method'],
                              folds=len(p['folds']), metrics=p['metrics'],
                              seed=p['seed'], gap=p['gap'], preprocessing=p.get('preprocessing'))
    if canonical_json(expected) != canonical_json(protocol):
        raise PermissionError('Protocol differs from reconstructed draft')
    if type(models) is not list or not models or len(models) > 3 or any(type(m) is not str for m in models) or len(set(models)) != len(models) or not set(models) <= set(MODELS[p['problem']]):
        raise ValueError('Unsupported model selection')
    data, kinds, _ = decode_capsule(raw, sha)
    indices = [data.columns.index(c) for c in p['features']]
    yi = data.columns.index(p['target'])
    if any(kinds[i] is Kind.DATETIME for i in indices):
        raise ValueError('Datetime features require explicit engineering')
    if data.quality()['target_copy_candidates']:
        raise PermissionError('Exact target copies must be removed before evaluation')
    # Detect duplicates after numeric normalization and exclusion of time/ID.
    keys = [canonical_json([float(row[i]) if kinds[i] in (Kind.FLOAT, Kind.INTEGER) and row[i] is not None else row[i] for i in indices]) for row in data.rows]
    for f in p['folds']:
        if {keys[i] for i in f['train']} & {keys[i] for i in f['validation']}:
            raise PermissionError('Duplicate feature projection across inner folds')
        if len(f['validation']) < 2:
            raise ValueError('At least two validation observations per fold')
        if any(all(data.rows[j][i] is None for j in f['train']) for i in indices):
            raise ValueError('Feature entirely missing in inner training fold')
    # Sparse encoding; also bound categorical dimensionality and fitting cost.
    if sum(len({r[i] for r in data.rows if r[i] is not None}) for i in indices if kinds[i] not in (Kind.FLOAT, Kind.INTEGER)) > 2048:
        raise ValueError('Categorical cardinality budget exceeded')
    if p['problem'] == 'classification':
        labels = [canonical_json(r[yi]) for r in data.rows]
        classes = set(labels)
        if not 2 <= len(classes) <= 32:
            raise ValueError('Classification class budget')
        for f in p['folds']:
            if {labels[i] for i in f['train']} != classes or {labels[i] for i in f['validation']} != classes:
                raise ValueError('Every class must have fold train and validation support')
    return data, kinds, p, models


def evaluate(raw, sha, options):
    import numpy as np
    from .preprocessing import build_transformer
    from sklearn.pipeline import Pipeline
    from sklearn.dummy import DummyRegressor, DummyClassifier
    from sklearn.linear_model import Ridge, LogisticRegression
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    from sklearn.metrics import (mean_absolute_error, mean_squared_error, r2_score,
                                 accuracy_score, balanced_accuracy_score, f1_score, log_loss)
    from threadpoolctl import threadpool_limits
    data, kinds, p, models = verify_request(raw, sha, options)
    idx = [data.columns.index(c) for c in p['features']]
    numeric = [j for j,i in enumerate(idx) if kinds[i] in (Kind.FLOAT, Kind.INTEGER)]
    categorical = [j for j in range(len(idx)) if j not in numeric]
    x = np.array([[float(row[i]) if j in numeric and row[i] is not None else
                   (canonical_json(row[i]).decode() if j in categorical and row[i] is not None else np.nan)
                   for j,i in enumerate(idx)] for row in data.rows], dtype=object)
    yi = data.columns.index(p['target'])
    regression = p['problem'] == 'regression'
    y = np.array([float(r[yi]) if regression else canonical_json(r[yi]).decode() for r in data.rows])
    seed = p['seed']
    temporal = p.get('preprocessing', {}).get('temporal')
    selection_enabled = p.get("preprocessing", {}).get("selection", "none") != "none"
    scores = []
    with threadpool_limits(limits=1):
        for model in models:
            fold_scores = []
            selection_counts = []
            for f in p['folds']:
                a,b = f['train'],f['validation']
                if model == 'dummy':
                    estimator = DummyRegressor() if regression else DummyClassifier(strategy='prior')
                elif model == 'ridge':
                    estimator = Ridge(alpha=1.,solver='lsqr')
                elif model == 'logistic':
                    estimator = LogisticRegression(max_iter=500,random_state=seed)
                else:
                    cls = RandomForestRegressor if regression else RandomForestClassifier
                    estimator = cls(n_estimators=32,max_depth=8,random_state=seed,n_jobs=1)
                fit_x, validation_x = x[a], x[b]
                fit_numeric, fit_features = numeric, p['features']
                if temporal:
                    from .temporal_features import fold_temporal_matrix
                    from .dataset import Role
                    time_names=[c for c,r in zip(data.columns,data.roles) if r is Role.TIME]
                    if len(time_names)!=1: raise PermissionError('Temporal role missing')
                    time_values=[row[data.columns.index(time_names[0])] for row in data.rows]
                    groups=None
                    if 'train_group_codes' in decode_capsule(raw, sha)[2]:
                        groups=decode_capsule(raw, sha)[2]['train_group_codes']
                    projected=fold_temporal_matrix(x,train=a, evaluation=b, feature_names=p['features'], spec=temporal,times=time_values,groups=groups)
                    fit_x,validation_x=projected['train'],projected['evaluation']
                    fit_numeric=numeric+projected['new_numeric']; fit_features=projected['feature_names']
                pipe = Pipeline([('preprocess',build_transformer(fit_numeric, categorical,p.get("preprocessing"),fit_features)), ('model',estimator)])
                pipe.fit(fit_x,y[a])
                if selection_enabled:
                    from .feature_selection import fitted_selection_audit
                    audit = fitted_selection_audit(pipe.named_steps["preprocess"])
                    selection_counts.append({k: audit[k] for k in ("input_count", "selected_count")})
                pred = pipe.predict(validation_x)
                metric = {}
                for m in p['metrics']:
                    if m == 'mae': v = mean_absolute_error(y[b],pred)
                    elif m == 'rmse': v = math.sqrt(mean_squared_error(y[b],pred))
                    elif m == 'r2':
                        if np.ptp(y[b]) == 0: raise ValueError('R2 undefined for constant validation target')
                        v = r2_score(y[b],pred)
                    elif m == 'accuracy': v = accuracy_score(y[b],pred)
                    elif m == 'balanced_accuracy': v = balanced_accuracy_score(y[b],pred)
                    elif m == 'f1_macro': v = f1_score(y[b],pred,average='macro',zero_division=0)
                    else: v = log_loss(y[b],pipe.predict_proba(validation_x),labels=pipe.classes_)
                    if not math.isfinite(v): raise ValueError('Nonfinite score')
                    metric[m] = float(v)
                fold_scores.append(metric)
            entry = {'model':model,'fold_scores':fold_scores,'summary':summarize(fold_scores,p['metrics'])}
            if selection_enabled: entry['selection_counts'] = selection_counts
            scores.append(entry)
    payload = {'format':'xtrust.cv.internal.v1','capsule_sha256':sha,'protocol_sha256':options['protocol']['sha256'],
               'scope':'INNER_CV_INTERNAL_ONLY','g03':'DRAFT_NOT_APPROVED','holdout_access':'BLOCKED',
               'champion':None,'pipeline':pipeline_id(p),
               'scores':scores}
    return {'payload':payload,'sha256':digest(canonical_json(payload))}


def summarize(folds, metrics):
    return {m:{'mean':statistics.mean([f[m] for f in folds]),
               'sample_std':statistics.stdev([f[m] for f in folds])} for m in metrics}


def validate_receipt(result, raw, sha, options):
    _,_,p,models = verify_request(raw,sha,options)
    if type(result) is not dict or set(result) != {'payload','sha256'} or type(result['payload']) is not dict:
        raise ValueError('CV result shape')
    body=result['payload']
    expected={'format':'xtrust.cv.internal.v1','capsule_sha256':sha,'protocol_sha256':options['protocol']['sha256'],
              'scope':'INNER_CV_INTERNAL_ONLY','g03':'DRAFT_NOT_APPROVED','holdout_access':'BLOCKED',
              'champion':None,'pipeline':pipeline_id(p)}
    if set(body)!=set(expected)|{'scores'} or any(body[k]!=v for k,v in expected.items()) or digest(canonical_json(body))!=result['sha256']:
        raise ValueError('CV receipt binding')
    if type(body['scores']) is not list or len(body['scores'])!=len(models):
        raise ValueError('CV model count')
    selection_enabled = p.get('preprocessing', {}).get('selection', 'none') != 'none'
    fields = {'model','fold_scores','summary'} | ({'selection_counts'} if selection_enabled else set())
    for entry,model in zip(body['scores'],models):
        if type(entry) is not dict or set(entry)!=fields or entry['model']!=model or type(entry['fold_scores']) is not list or len(entry['fold_scores'])!=len(p['folds']):
            raise ValueError('CV fold shape')
        if selection_enabled:
            counts = entry['selection_counts']
            if type(counts) is not list or len(counts) != len(p['folds']):
                raise ValueError('Selection audit fold count')
            for c in counts:
                if type(c) is not dict or set(c) != {'input_count','selected_count'} or any(type(v) is not int for v in c.values()) or not 1 <= c['selected_count'] <= c['input_count']:
                    raise ValueError('Selection audit count range')
        for f in entry['fold_scores']:
            if type(f) is not dict or set(f)!=set(p['metrics']): raise ValueError('CV metrics')
            for m,v in f.items():
                if type(v) not in (float,int) or not math.isfinite(v) or (m!='r2' and v<0) or (m in ('accuracy','balanced_accuracy','f1_macro') and v>1) or (m=='r2' and v>1):
                    raise ValueError('CV score range')
        if canonical_json(entry['summary'])!=canonical_json(summarize(entry['fold_scores'],p['metrics'])):
            raise ValueError('CV summary mismatch')


def advise(result, raw, sha, options):
    """Compare matched inner folds against dummy, never declare a champion."""
    validate_receipt(result,raw,sha,options)
    scores=result['payload']['scores']
    baseline=next((s for s in scores if s['model']=='dummy'),None)
    comparisons=[]
    if baseline is not None:
        for s in scores:
            if s is baseline:continue
            for m in options['protocol']['payload']['metrics']:
                direction=-1 if m in ('mae','rmse','log_loss') else 1
                delta=[direction*(a[m]-b[m]) for a,b in zip(s['fold_scores'],baseline['fold_scores'])]
                comparisons.append({'model':s['model'],'metric':m,
                                    'mean_improvement':statistics.mean(delta),
                                    'better_folds':sum(x>0 for x in delta),'folds':len(delta)})
    return {'scope':'INNER_CV_INTERNAL_ONLY','receipt_sha256':result['sha256'],
            'comparisons':comparisons,'baseline_available':baseline is not None,
            'next_action':'REVIEW_FOLD_SENSITIVITY' if baseline else 'ADD_DUMMY_BASELINE',
            'limitations':['Descriptive paired fold deltas, not independent statistical tests.',
                           'No selection, approval, significance claim or external holdout evaluation.'],
            'auto_execute':False,'g03':'DRAFT_NOT_APPROVED','g04_g07':'LOCKED','production_access':'BLOCKED'}
