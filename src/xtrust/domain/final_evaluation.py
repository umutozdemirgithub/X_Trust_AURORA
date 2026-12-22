"""Internal final scoring primitive. Authorization and one-shot ledger are external."""
import math
from .artifacts import canonical_json, digest
from .capsule_cv import verify_request
from .final_partition_reader import read_test_projection
from .schema import Kind


def evaluate_final(raw, vault_sha, capsule, capsule_sha, options, model, private_key):
    import numpy as np
    from .preprocessing import build_transformer
    from sklearn.pipeline import Pipeline
    from sklearn.dummy import DummyRegressor, DummyClassifier
    from sklearn.linear_model import Ridge, LogisticRegression
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    from sklearn import metrics
    from threadpoolctl import threadpool_limits
    train, kinds, p, models = verify_request(capsule, capsule_sha, options)
    if model not in models:
        raise ValueError('Model not preregistered')
    test = read_test_projection(raw, vault_sha, capsule, private_key)
    idx = [train.columns.index(c) for c in p['features']]
    numeric = [j for j,i in enumerate(idx) if kinds[i] in (Kind.FLOAT, Kind.INTEGER)]
    categorical = [j for j in range(len(idx)) if j not in numeric]
    def matrix(data):
        return np.array([[np.nan if row[i] is None else float(row[i]) if j in numeric else canonical_json(row[i]).decode() for j,i in enumerate(idx)] for row in data.rows], dtype=object)
    yi = train.columns.index(p['target'])
    reg = p['problem'] == 'regression'
    def labels(data):
        if any(r[yi] is None for r in data.rows):
            raise ValueError('Missing target')
        return np.array([float(r[yi]) if reg else canonical_json(r[yi]).decode() for r in data.rows])
    x, z, y, t = matrix(train), matrix(test), labels(train), labels(test)
    fit_numeric, fit_features = numeric, p['features']
    temporal = p.get('preprocessing',{}).get('temporal')
    if temporal:
        from .dataset import Role
        from .temporal_features import fold_temporal_matrix
        time_cols=[c for c,r in zip(train.columns,train.roles) if r is Role.TIME]
        if len(time_cols)!=1: raise PermissionError('Temporal role required')
        time_idx=train.columns.index(time_cols[0])
        train_time=[row[time_idx] for row in train.rows]
        test_time=[row[time_idx] for row in test.rows]
        if any(type(t) not in (int,float) for t in train_time+test_time):
            raise PermissionError('Temporal timestamps missing from sealed test projection')
        combined=np.concatenate([x,z],axis=0)
        projected=fold_temporal_matrix(combined,train=list(range(len(x))),
             evaluation=list(range(len(x),len(x)+len(z))),feature_names=p['features'],
             spec=temporal,times=train_time+test_time)
        x,z=projected['train'],projected['evaluation']
        fit_numeric=numeric+projected['new_numeric'];fit_features=projected['feature_names']
    if len(t) < 2 or (not reg and set(t) != set(y)):
        raise ValueError('Insufficient test support')
    if model == 'dummy':
        estimator = DummyRegressor() if reg else DummyClassifier(strategy='prior')
    elif model == 'ridge':
        estimator = Ridge(alpha=1.,solver='lsqr')
    elif model == 'logistic':
        estimator = LogisticRegression(max_iter=500,random_state=p['seed'])
    else:
        cls = RandomForestRegressor if reg else RandomForestClassifier
        estimator = cls(n_estimators=32,max_depth=8,random_state=p['seed'],n_jobs=1)
    pipe = Pipeline([('preprocess',build_transformer(fit_numeric, categorical,p.get("preprocessing"),fit_features)), ('model',estimator)])
    scores = {}
    with threadpool_limits(limits=1):
        pipe.fit(x,y)
        pred = pipe.predict(z)
        for m in p['metrics']:
            if m == 'mae': v = metrics.mean_absolute_error(t,pred)
            elif m == 'rmse': v = math.sqrt(metrics.mean_squared_error(t,pred))
            elif m == 'r2':
                if np.ptp(t) == 0: raise ValueError('Undefined test R2')
                v = metrics.r2_score(t,pred)
            elif m == 'accuracy': v = metrics.accuracy_score(t,pred)
            elif m == 'balanced_accuracy': v = metrics.balanced_accuracy_score(t,pred)
            elif m == 'f1_macro': v = metrics.f1_score(t,pred,average='macro',zero_division=0)
            elif m == 'log_loss': v = metrics.log_loss(t,pipe.predict_proba(z),labels=pipe.classes_)
            else: raise ValueError('Unsupported metric')
            if not math.isfinite(v): raise ValueError('Nonfinite score')
            scores[m] = float(v)
    payload = {'format':'xtrust.final.internal.v1','vault_sha256':vault_sha,'capsule_sha256':capsule_sha,'protocol_sha256':options['protocol']['sha256'],'model':model,'train_rows':len(y),'test_rows':len(t),'scores':scores,'scope':'TRAIN_FIT_TEST_SCORE','authorization':False}
    return {'payload':payload,'sha256':digest(canonical_json(payload))}
