"""The existing fold-local preprocessing policy, shared by CV and final scoring.

Audit reads only a verified train capsule. It returns aggregates, never
transformed row data, fit statistics, or external holdout observations.
"""
from .dataset import Role
from .schema import Kind
from .artifacts import canonical_json, digest
from .train_capsule import decode_capsule

PIPELINE_ID = 'fold_local_median_scale_mode_onehot_v1'


def normalize_policy(policy):
    defaults = {'numeric_imputation':'median','scaling':'standard','categorical_imputation':'most_frequent','outliers':'none','transformation':'none'}
    if policy is None: return defaults
    if type(policy) is not dict or set(policy)-set(defaults)-{'columns','engineering','selection','numeric_order','temporal'}: raise ValueError('Unsupported preprocessing policy')
    result = {**defaults, **{k:v for k,v in policy.items() if k not in ("columns","engineering","selection","numeric_order","temporal")}}
    allowed = {'numeric_imputation':('median','mean','most_frequent'), 'scaling':('standard','robust','minmax','none'), 'categorical_imputation':('most_frequent','constant'),'outliers':('none','quantile_clip'),'transformation':('none','signed_log1p')}
    if any(type(v) is not str or v not in allowed[k] for k,v in result.items()): raise ValueError('Unsupported preprocessing strategy')
    overrides = policy.get('columns', {})
    if type(overrides) is not dict: raise ValueError('Invalid column overrides')
    clean = {}
    for name, options in overrides.items():
        if type(name) is not str or not name or type(options) is not dict or not options or set(options)-set(allowed):
            raise ValueError('Invalid column override')
        if any(type(v) is not str or v not in allowed[k] for k,v in options.items()):
            raise ValueError('Unsupported column strategy')
        clean[name] = dict(options)
    for key, choices in {'engineering':('none','quadratic','interaction'),'selection':('none','variance_zero','variance_001','f_regression_50','f_classification_50','mi_regression_50','mi_classification_50','embedded_regression','embedded_classification','rfe_regression_50','rfe_classification_50')}.items():
        value = policy.get(key,'none')
        if type(value) is not str or value not in choices: raise ValueError('Unsupported '+key)
        if value != 'none': result[key] = value
    order = policy.get('numeric_order', 'clip_transform_scale')
    if order not in ('clip_transform_scale', 'transform_clip_scale'):
        raise ValueError('Unsupported numeric operation order')
    if order != 'clip_transform_scale': result['numeric_order'] = order
    if 'temporal' in policy:
        from .temporal_features import validate_temporal
        result['temporal'] = validate_temporal(policy['temporal'])
    if clean: result['columns'] = clean
    return result


def pipeline_id(protocol):
    policy = normalize_policy(protocol.get('preprocessing'))
    if policy == normalize_policy(None): return PIPELINE_ID
    identity = {k:v for k,v in policy.items() if k not in ('outliers','transformation') or v != 'none'}
    return 'fold_local_custom_v1:'+digest(canonical_json(identity))


def build_transformer(numeric, categorical, policy=None, feature_names=None):
    """Construct an unfitted transformer. Custom policies are opt-in; callers
    must bind them to their protocol before using them for scientific scoring."""
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler, RobustScaler, MinMaxScaler
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    policy = normalize_policy(policy)
    engineering = policy.pop('engineering','none')
    selection = policy.pop('selection','none')
    policy.pop('temporal', None)  # Causal fold projection is performed before this transformer.
    if engineering != 'none' or selection != 'none':
        from sklearn.feature_selection import VarianceThreshold, SelectPercentile, f_regression, f_classif
        from sklearn.preprocessing import PolynomialFeatures
        if engineering == 'interaction' and len(numeric)<2:
            raise ValueError('Interaction requires at least two numeric features')
        if engineering != 'none' and (not numeric or len(numeric)>32):
            raise ValueError('Numeric engineering requires 1–32 numeric features')
        if engineering != 'none' and not policy.get('columns'):
            names = feature_names or [str(i) for i in range(len(numeric)+len(categorical))]
            policy = {**policy,'columns':{names[numeric[0]]:{'scaling':policy['scaling']}}}
            feature_names = names
        base = build_transformer(numeric,categorical,policy,feature_names)
        if engineering == 'interaction':
            numeric_branches = [(name, branch, indices) for name, branch, indices in base.transformers if all(i in numeric for i in indices)]
            categorical_branches = [(name, branch, indices) for name, branch, indices in base.transformers if not all(i in numeric for i in indices)]
            # Remap indices into the numeric-only projection, preserving branch order.
            positions = {i:j for j,i in enumerate(numeric)}
            numeric_base = ColumnTransformer([(name, branch, [positions[i] for i in indices]) for name,branch,indices in numeric_branches])
            interaction = Pipeline([('numeric',numeric_base),('interaction',PolynomialFeatures(degree=2,interaction_only=True,include_bias=False))])
            base = ColumnTransformer([('interactions',interaction,numeric), *categorical_branches])
        elif engineering != 'none':
            # Expand numeric branches only, after scaling; never expand one-hot categories.
            branches = []
            for name, branch, indices in base.transformers:
                if all(i in numeric for i in indices):
                    branch = Pipeline([*branch.steps, ('quadratic',PolynomialFeatures(degree=2,include_bias=False))])
                branches.append((name,branch,indices))
            base = ColumnTransformer(branches)
        if selection == 'none': return base
        if selection in ('f_regression_50','f_classification_50'):
            selector = SelectPercentile(f_regression if selection == 'f_regression_50' else f_classif, percentile=50)
        elif selection.startswith(('mi_', 'embedded_', 'rfe_')):
            from .feature_selection import advanced_selector
            selector = advanced_selector(selection)
        else:
            selector = VarianceThreshold(0.01 if selection == 'variance_001' else 0.0)
        return Pipeline([('columns',base),('selection',selector)])
    overrides = policy.get('columns', {})
    if overrides:
        if feature_names is None or len(set(feature_names)) != len(feature_names) or not set(overrides) <= set(feature_names):
            raise ValueError('Unknown preprocessing feature')
        branches = []
        for i in [*numeric, *categorical]:
            options = overrides.get(feature_names[i], {})
            permitted = {'numeric_imputation','scaling','outliers','transformation'} if i in numeric else {'categorical_imputation'}
            if set(options)-permitted: raise ValueError('Column strategy incompatible with feature type')
            local = {**{k:v for k,v in policy.items() if k != 'columns'}, **options}
            branch = build_transformer([0] if i in numeric else [], [0] if i in categorical else [], local)
            branches.append((f'feature_{i}', branch.transformers[0][1], [i]))
        return ColumnTransformer(branches)
    impute=policy['numeric_imputation']
    scale=policy['scaling']
    cat=policy['categorical_imputation']
    scalers={'standard':StandardScaler,'robust':RobustScaler,'minmax':MinMaxScaler,'none':None}
    from sklearn.preprocessing import FunctionTransformer
    from .preprocessing_transforms import QuantileClipper, signed_log1p
    transforms = []
    if numeric:
        steps=[('impute',SimpleImputer(strategy=impute))]
        optional = []
        if policy['outliers']=='quantile_clip': optional.append(('clip',QuantileClipper()))
        if policy['transformation']=='signed_log1p': optional.append(('transform',FunctionTransformer(signed_log1p, feature_names_out="one-to-one")))
        if policy.get('numeric_order') == 'transform_clip_scale': optional.reverse()
        steps.extend(optional)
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
            'pipeline':pipeline_id(p),'g03':'DRAFT_NOT_APPROVED','holdout_access':'BLOCKED'}


def preview_feature(raw, sha, name, policy=None):
    """Descriptive train-only preview, never a fitted CV artifact."""
    import numpy as np
    data, kinds, _ = decode_capsule(raw, sha)
    policy = normalize_policy(policy)
    features = {n for n,r in zip(data.columns,data.roles) if r is Role.FEATURE}
    if name not in features or not set(policy.get('columns',{})) <= features:
        raise ValueError('Unknown preview feature')
    i = data.columns.index(name)
    if kinds[i] not in (Kind.INTEGER, Kind.FLOAT):
        raise ValueError('Numeric preview only')
    x = np.array([float(r[i]) if r[i] is not None else np.nan for r in data.rows]).reshape(-1,1)
    if not np.isfinite(x).any(): raise ValueError('No observed numeric values')
    local = {k:v for k,v in policy.items() if k not in ('columns','engineering','selection','temporal')}
    local.update(policy.get('columns',{}).get(name,{}))
    if 'categorical_imputation' in policy.get('columns',{}).get(name,{}): raise ValueError('Incompatible feature policy')
    y = build_transformer([0],[],local).fit_transform(x)
    def stats(a):
        a = np.asarray(a,dtype=float).ravel(); valid=a[np.isfinite(a)]
        return {'count':int(valid.size),'missing':int(a.size-valid.size),'mean':float(valid.mean()),'std':float(valid.std()),'min':float(valid.min()),'max':float(valid.max())}
    def histogram(a):
        valid = np.asarray(a, dtype=float).ravel()
        valid = valid[np.isfinite(valid)]
        counts, edges = np.histogram(valid, bins=min(20, max(1, int(np.sqrt(valid.size)))))
        return [{'x':float(lo+(hi-lo)/2), 'y':int(count)} for lo,hi,count in zip(edges[:-1],edges[1:],counts)]
    return {'histograms':{'before':histogram(x),'after':histogram(y)},'preview_excludes':['engineering','selection'],'scope':'TRAIN_ONLY_DESCRIPTIVE_PREVIEW','feature':name,'before':stats(x),'after':stats(y),'pipeline':pipeline_id({'preprocessing':policy}),'holdout_access':'BLOCKED','gate_approval':False}
