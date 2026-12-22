"""Strict, auditable Studio policy planning. Never operates on holdout rows."""
from __future__ import annotations
from .preprocessing import normalize_policy, build_transformer, pipeline_id
from .artifacts import canonical_json, digest

ORDER = ('imputation','outliers','transformation','scaling','engineering','selection')


def validate_studio(policy, *, feature_names, numeric_features, problem, split_method, cv_method, gap=0):
    """Return a reproducible unfitted pipeline plan, not an approval or result."""
    p=normalize_policy(policy)
    if type(feature_names) not in (list,tuple) or any(type(x) is not str or not x for x in feature_names) or len(set(feature_names))!=len(feature_names):
        raise ValueError('Invalid feature identity')
    if type(numeric_features) not in (list,tuple) or not set(numeric_features) <= set(feature_names):
        raise ValueError('Invalid numeric feature identity')
    if problem not in ('regression','classification'):
        raise ValueError('Unsupported problem')
    if type(gap) is not int or gap<0:
        raise ValueError('Invalid temporal embargo')
    if p.get('selection','none').startswith(('f_','mi_','embedded_','rfe_')) and p['selection'].split('_')[1]!=problem:
        raise ValueError('Supervised selector incompatible with target')
    if p.get('temporal'):
        if split_method not in ('temporal','rolling') or cv_method != 'walk_forward' or gap < p['temporal']['horizon']-1:
            raise PermissionError('Temporal features require horizon-aware walk-forward CV')
        if not set(p['temporal']['features']) <= set(numeric_features):
            raise ValueError('Temporal sources must be numeric features')
    extras=[]
    if p.get('temporal'):
        t=p['temporal']
        extras=[f'{name}__lag_{lag}' for name in t['features'] for lag in t['lags']]
        extras += [f'{name}__rolling_{stat}_{w}_h{t["horizon"]}' for name in t['features'] for w in t['windows'] for stat in ('mean','median','std','min','max')]
    if set(extras)&set(feature_names): raise ValueError('Generated feature identity collision')
    all_names=list(feature_names)+extras
    numeric=[i for i,n in enumerate(all_names) if n in numeric_features or i>=len(feature_names)]
    categorical=[i for i in range(len(feature_names)) if i not in numeric]
    build_transformer(numeric,categorical,p,all_names)
    order=list(ORDER)
    if p.get('numeric_order') == 'transform_clip_scale':
        order=['imputation','transformation','outliers','scaling','engineering','selection']
    stages=[{'id':k,'position':i,'fitted_scope':'INNER_TRAIN_FOLD_ONLY'} for i,k in enumerate(order)]
    plan={'format':'xtrust.studio.plan.v1','scope':'UNFITTED_TRAIN_ONLY_PLAN',
          'pipeline':pipeline_id({'preprocessing':p}), 'stages':stages,'policy':p,
          'features':list(feature_names),'generated_features':extras,
          'feature_selection':p.get('selection','none'),
          'warnings':(['Temporal fold histories are derived from training rows only; no validation/test feedback.'] if extras else []),
          'holdout_access':'BLOCKED','gate_approval':False}
    return {**plan,'audit_sha256':digest(canonical_json(plan))}


def advisor(plan):
    if plan.get('scope')!='UNFITTED_TRAIN_ONLY_PLAN' or plan.get('holdout_access')!='BLOCKED' or \
       digest(canonical_json({k:v for k,v in plan.items() if k!='audit_sha256'}))!=plan.get('audit_sha256'):
        raise PermissionError('Unverified studio plan')
    # Provide transparent, deterministic notes; not a substitute for fitted validation.
    notes=['Use nested or preregistered cross-validation for supervised feature selection.',
           'Inspect fold-by-fold feature stability; an unfitted plan is not an accuracy estimate.']
    if plan.get('generated_features'):
        notes.append('Confirm forecast horizon and observation availability before interpreting temporal metrics.')
    if plan.get('feature_selection')=='none':
        notes.append('No feature selection was requested; review dimensionality and model complexity.')
    return {'scope':'RULE_BASED_PLAN_ADVISOR','recommendations':notes,'gate_approval':False}
