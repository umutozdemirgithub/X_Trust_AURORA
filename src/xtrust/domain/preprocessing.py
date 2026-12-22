"""The existing fold-local preprocessing policy, shared by CV and final scoring.

Audit reads only a verified train capsule. It returns aggregates, never
transformed row data, fit statistics, or external holdout observations.
"""
from .dataset import Role
from .schema import Kind
from .artifacts import canonical_json, digest
from .train_capsule import decode_capsule

PIPELINE_ID = 'fold_local_median_scale_mode_onehot_v1'


def build_transformer(numeric, categorical, policy=None):
    """Construct an unfitted transformer. Custom policies are opt-in; callers
    must bind them to their protocol before using them for scientific scoring."""
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler, RobustScaler, MinMaxScaler
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    policy = {} if policy is None else policy
    if not isinstance(policy, dict) or set(policy)-{'numeric_imputation','scaling','categorical_imputation'}:
        raise ValueError('Unsupported preprocessing policy')
    impute=policy.get('numeric_imputation','median')
    scale=policy.get('scaling','standard')
    cat=policy.get('categorical_imputation','most_frequent')
    scalers={'standard':StandardScaler,'robust':RobustScaler,'minmax':MinMaxScaler,'none':None}
    if impute not in ('median','mean','most_frequent') or scale not in scalers or cat not in ('most_frequent','constant'):
        raise ValueError('Unsupported preprocessing strategy')
    transforms = []
    if numeric:
        steps=[('impute',SimpleImputer(strategy=impute))]
        if scalers[scale] is not None: steps.append(('scale',scalers[scale]()))
        transforms.append(('numeric',Pipeline(steps),numeric))
    if categorical:
        transforms.append(('categorical', Pipeline([('impute', SimpleImputer(strategy=cat,fill_value='__XTRUST_MISSING__')),
                                                     ('encode', OneHotEncoder(handle_unknown='ignore'))]), categorical))
    return ColumnTransformer(transforms)


def audit(raw, sha):
    data, kinds, meta = decode_capsule(raw, sha)
    quality = data.quality()
    copies = {x[0] for x in quality['target_copy_candidates']}
    features, blockers, warnings = [], [], []
    categories = 0
    target = None
    for i, (name, role, kind) in enumerate(zip(data.columns, data.roles, kinds)):
        if role is Role.TARGET:
            target = {'name':name, 'kind':kind.value, 'missing':quality['missing'][name]}
        if role is not Role.FEATURE:
            continue
        values = [r[i] for r in data.rows if r[i] is not None]
        distinct = len({canonical_json(v) for v in values})
        numeric = kind in (Kind.INTEGER, Kind.FLOAT)
        if not numeric:
            categories += distinct
        issues = []
        if not values: issues.append('All values missing')
        if name in copies: issues.append('Exact target copy')
        if kind is Kind.DATETIME: issues.append('Datetime engineering required')
        if issues: blockers.extend(f'{name}: {issue}' for issue in issues)
        if distinct <= 1 and values: warnings.append(f'{name}: constant feature')
        features.append({'name':name,'kind':kind.value,'missing':quality['missing'][name],
                         'distinct':distinct,'pipeline': 'Median → StandardScaler' if numeric else
                         'Mode → OneHotEncoder (unknown ignored)' if kind is not Kind.DATETIME else 'Unsupported',
                         'status':'BLOCKED' if issues else 'REVIEW' if distinct <= 1 else 'READY'})
    if not features or data.roles.count(Role.TARGET)!=1: blockers.append('One target and at least one feature required')
    if target and target['missing']: blockers.append('Missing target values')
    if categories > 2048: blockers.append('Categorical cardinality exceeds 2048')
    if quality['duplicate_rows']: warnings.append('Duplicate rows in training projection; inner-fold overlap is checked during draft validation')
    method = meta['split_method']
    payload = {'scope':'TRAIN_ONLY','capsule_sha256':sha,'split_method':method,'train_rows':len(data.rows),
               'features':features,'target':target,'blockers':blockers,'warnings':warnings,
               'pipeline':PIPELINE_ID,'cv_methods':['group_kfold'] if method=='group' else
               ['walk_forward'] if method in ('temporal','rolling') else ['kfold','stratified'],
               'holdout_access':'BLOCKED','gate_approval':False}
    return {**payload, 'audit_sha256':digest(canonical_json(payload))}


def preview_protocol(raw, sha, receipt, models):
    """Check exact CV contract without fitting or submitting any jobs."""
    from .capsule_cv import verify_request
    _, _, p, _ = verify_request(raw, sha, {'protocol':receipt, 'models':models})
    return {'scope':'INNER_CV_PLAN_ONLY','folds':[{'fold':i+1,'fit_rows':len(f['train']),
            'validation_rows':len(f['validation'])} for i,f in enumerate(p['folds'])],
            'pipeline':PIPELINE_ID,'g03':'DRAFT_NOT_APPROVED','holdout_access':'BLOCKED'}
