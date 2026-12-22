"""Immutable train-only protocol draft; never a G03 approval or training run."""
from .artifacts import canonical_json,digest
from .train_capsule import decode_capsule
from .dataset import Role

def draft_protocol(raw,sha,*,problem,method,folds,metrics,seed=42,gap=0,preprocessing=None):
    from sklearn.model_selection import KFold,StratifiedKFold,TimeSeriesSplit,GroupKFold
    data,kinds,meta=decode_capsule(raw,sha)
    features=[c for c,r in zip(data.columns,data.roles) if r is Role.FEATURE]
    targets=[c for c,r in zip(data.columns,data.roles) if r is Role.TARGET]
    if not features or len(targets)!=1: raise ValueError('Single target and explicit features required')
    if type(folds) is not int or not 2<=folds<=10 or len(data.rows)<folds+1 or type(seed) is not int or not 0<=seed<2**32 or type(gap) is not int or not 0<=gap<=1000:
        raise ValueError('Invalid CV budget')
    supported={'regression':{'mae','rmse','r2'},'classification':{'accuracy','balanced_accuracy','f1_macro','log_loss'}}
    if problem not in supported or type(metrics) not in (list,tuple) or not metrics or len(metrics)!=len(set(metrics)) or not set(metrics)<=supported[problem]:
        raise ValueError('Invalid metrics for declared problem')
    y=[r[data.columns.index(targets[0])] for r in data.rows]
    if any(v is None for v in y):raise ValueError('Target missingness')
    if problem=='regression' and any(type(v) not in (int,float) for v in y):raise ValueError('Numeric regression target required')
    n=len(y)
    if meta['split_method']=='group':
        codes=meta.get('train_group_codes')
        if method!='group_kfold' or gap or codes is None:raise PermissionError('Group-aware capsule and group_kfold required')
        if len(set(codes))<folds:raise ValueError('Insufficient training groups')
        iterator=GroupKFold(n_splits=folds).split(range(n),y,groups=codes)
    elif meta['split_method'] in ('temporal','rolling'):
        if method!='walk_forward' or not meta['ordered_train']:raise PermissionError('Temporal split requires walk-forward')
        times=[c for c,r in zip(data.columns,data.roles) if r is Role.TIME]
        if len(times)!=1:raise ValueError('Time role required')
        time=[r[data.columns.index(times[0])] for r in data.rows]
        if any(type(t) not in (int,float) for t in time) or any(b<=a for a,b in zip(time,time[1:])):raise ValueError('Strictly increasing timestamps required')
        iterator=TimeSeriesSplit(n_splits=folds,gap=gap).split(range(n))
    elif method=='stratified' and problem=='classification' and not gap:
        from collections import Counter
        labels=[canonical_json(v).decode() for v in y]
        if len(set(labels))<2 or min(Counter(labels).values())<folds:raise ValueError('Class support below fold count')
        iterator=StratifiedKFold(n_splits=folds,shuffle=True,random_state=seed).split(range(n),labels)
    elif method=='kfold' and not gap:
        iterator=KFold(n_splits=folds,shuffle=True,random_state=seed).split(range(n))
    else:raise ValueError('Unsupported CV method')
    result=[]
    for a,b in iterator:
        train=a.tolist();val=b.tolist()
        if set(train)&set(val) or not train or not val:raise ValueError('Invalid fold')
        if meta['split_method']=='group' and {codes[i] for i in train}&{codes[i] for i in val}:
            raise PermissionError('Inner group leakage')
        result.append({'train':train,'validation':val})
    payload={'format':'xtrust.protocol.draft.v1','capsule_sha256':sha,'split_hash':meta['split_hash'],'problem':problem,
             'target':targets[0],'features':features,'method':method,'folds':result,'metrics':list(metrics),'seed':seed,'gap':gap,
             'pipeline_policy':'Fit all transformations on each inner train fold only',
             'g03':'DRAFT_NOT_APPROVED','test_access':'BLOCKED','training_authorized':False}
    from .preprocessing import normalize_policy
    policy = normalize_policy(preprocessing)
    selection = policy.get("selection")
    if selection and selection.startswith(("f_", "mi_", "embedded_", "rfe_")) and selection.split("_")[1] != problem:
        raise ValueError("Feature selection incompatible with declared problem")
    if any(policy.get(k) for k in ('columns','engineering','selection')):
        from .schema import Kind
        from .preprocessing import build_transformer
        numeric = [j for j,c in enumerate(features) if kinds[data.columns.index(c)] in (Kind.INTEGER, Kind.FLOAT)]
        build_transformer(numeric, [j for j in range(len(features)) if j not in numeric], policy, features)
    if policy != normalize_policy(None): payload['preprocessing'] = {k:v for k,v in policy.items() if k not in ('outliers','transformation') or v != 'none'}
    return {'payload':payload,'sha256':digest(canonical_json(payload))}
