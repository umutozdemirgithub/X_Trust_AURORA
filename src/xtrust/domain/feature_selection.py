"""Deterministic supervised selectors fitted inside the scientific pipeline."""
from functools import partial
from sklearn.feature_selection import SelectPercentile, mutual_info_regression, mutual_info_classif, SelectFromModel, RFE
from sklearn.ensemble import ExtraTreesRegressor, ExtraTreesClassifier
from sklearn.preprocessing import FunctionTransformer
from sklearn.pipeline import Pipeline


def dense_bounded(x):
    if x.shape[0] * x.shape[1] > 2_000_000:
        raise ValueError('Mutual information dense input exceeds resource limit')
    return x.toarray() if hasattr(x, 'toarray') else x


def advanced_selector(method):
    classification = 'classification' in method
    if method.startswith('mi_'):
        score = mutual_info_classif if classification else mutual_info_regression
        return Pipeline([('dense', FunctionTransformer(dense_bounded)),
                         ('filter', SelectPercentile(partial(score, random_state=42), percentile=50))])
    model = (ExtraTreesClassifier if classification else ExtraTreesRegressor)(n_estimators=32, random_state=42, n_jobs=1)
    if method.startswith('embedded_'):
        return SelectFromModel(model, threshold='mean')
    if method.startswith('rfe_'):
        return RFE(model, n_features_to_select=0.5, step=0.25)
    raise ValueError('Unknown selection method')
