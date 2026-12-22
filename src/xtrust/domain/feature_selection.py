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


def fitted_selection_audit(transformer, feature_names=None):
    """Inspect a fitted preprocessing pipeline without fitting or reading rows.

    Positions refer to the transformed feature space, not raw columns.
    """
    import numpy as np
    from sklearn.utils.validation import check_is_fitted
    if not isinstance(transformer, Pipeline) or 'selection' not in transformer.named_steps:
        raise ValueError('No fitted feature selection stage')
    selector = transformer.named_steps['selection']
    if isinstance(selector, Pipeline):
        selector = selector.named_steps['filter']
    check_is_fitted(selector)
    mask = np.asarray(selector.get_support(), dtype=bool)
    if mask.ndim != 1 or not mask.size or not mask.any():
        raise ValueError('Feature selection produced no usable features')
    result = {'scope': 'FITTED_TRAINING_SELECTOR', 'coordinate_space': 'TRANSFORMED_FEATURES',
            'input_count': int(mask.size), 'selected_count': int(mask.sum()),
            'selected_positions': np.flatnonzero(mask).tolist(),
            'excluded_positions': np.flatnonzero(~mask).tolist()}

    if feature_names is not None:
        names = list(feature_names)
        if any(not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names):
            raise ValueError('Invalid input feature names')
        transformed = transformer.named_steps['columns'].get_feature_names_out(names).tolist()
        if len(transformed) != mask.size or len(set(transformed)) != len(transformed):
            raise ValueError('Ambiguous transformed feature identity')
        result['selected_names'] = [transformed[i] for i in result['selected_positions']]
        result['excluded_names'] = [transformed[i] for i in result['excluded_positions']]
    return result
