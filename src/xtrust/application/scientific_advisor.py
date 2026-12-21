"""Method-specific, read-only scientific interpretation for verified train receipts.

Text below is cautionary guidance, not trained recommendations, gate evidence,
statistical significance determination, or a model-selection decision.
"""
from xtrust.domain.engine_inventory import ALL_METHODS

# Explicit coverage of every current method; no silently generic green-check states.
NOTES = {
 'profile': 'Inspect observation count, column types and missingness before modeling.',
 'types': 'Inferred datatypes are suggestions; verify semantics and units with the data owner.',
 'cardinality': 'Very high-cardinality nominal fields can amplify sparsity and overfitting.',
 'constant': 'Near-constant features require context; do not remove protected indicators automatically.',
 'missingness': 'Descriptive missingness alone does not distinguish MCAR, MAR and MNAR.',
 'duplicates': 'Exact duplicate flags require entity and repeated-measurement review.',
 'fuzzy_duplicates': 'Similarity-based duplicate candidates can be legitimate distinct observations.',
 'format_audit': 'Check normalization, locale, units and encoding before transformation.',
 'range_audit': 'Domain thresholds must be established externally; out of range is not necessarily invalid.',
 'separability': 'In-sample separability does not establish holdout classification performance.',
 'train_window_drift': 'Adjacent training-window comparisons are exploratory, not external deployment drift proof.',
 'summary': 'Robust location and dispersion do not resolve missingness or selection bias.',
 'bootstrap_mean': 'Bootstrap intervals depend on sampling assumptions; time-dependent rows need block methods.',
 'mean_interval': 'Interpret confidence intervals only under the stated sampling assumptions.',
 'shape': 'Skewness and kurtosis are sample estimates, sensitive to outliers and sample size.',
 'shapiro': 'Normality tests can be sample-size sensitive; review Q-Q diagnostics and independence.',
 'anderson_normal': 'Critical values are distribution-specific; do not interpret as a causal result.',
 'normal_qq': 'Tail departures can indicate non-normality; sample dependence affects interpretation.',
 'zero_mass': 'Separate structural zeros from censored or missing values before modeling.',
 'kde': 'Density shape depends on bandwidth and boundary behavior; modes are not validated clusters.',
 'iqr_outliers': 'IQR outliers are flags, not errors; do not delete measurements automatically.',
 'isolation_forest': 'In-sample anomaly scores are exploratory, not certified abnormality labels.',
 'lof': 'LOF scores depend on neighborhood scale and may behave poorly on sparse spaces.',
 'label_conflicts': 'Repeated feature vectors with different targets require label provenance review.',
 'embedding_shift': 'Embedding-space differences depend on feature scaling and representation stability.',
 'pearson': 'Pearson measures linear association; correlation does not imply causation.',
 'spearman': 'Spearman assesses monotonic rank association and is sensitive to ties.',
 'kendall': 'Kendall rank concordance may require tie-aware interpretation.',
 'histogram_mi': 'Histogram mutual information is bin-dependent and not causal evidence.',
 'vif': 'High VIF indicates linear dependency among features; thresholds are contextual.',
 'feature_target': 'Train-only feature-target association is not validated predictive importance.',
 'pca': 'PCA is centered but not standardized here; units affect component directions.',
 'tsne': 't-SNE global distances, cluster sizes and intercluster separations are unreliable.',
 'silhouette': 'Silhouette quality is conditional on the clustering assignment and distance metric.',
 'seasonality': 'Seasonal decomposition needs repeated periods and stable sampling intervals.',
 'trend': 'Linear trends are descriptive and may hide breaks, autocorrelation and seasonality.',
 'stationarity_screen': 'This is a descriptive two-window mean comparison, NOT a unit-root test.',
 'acf': 'Autocorrelation describes lag dependence; significance bands require extra assumptions.',
 'welch': 'PSD interpretation depends on sampling frequency, segment size and stationarity.',
 'temporal_gaps': 'Irregular timestamps can invalidate uniform-sampling spectral methods.',
 'class_balance': 'Select stratification and decision metrics based on class costs, not only ratios.',
 'target_copy': 'Potential target copies require provenance review; no automatic feature removal.',
 'text_profile': 'Token counts are language- and preprocessing-dependent; no text semantics inferred.',
 'hypotheses': 'Generated hypotheses need preregistration and independent confirmatory validation.',
 'blueprint': 'Suggested pipeline is advisory; fit preprocessing on training folds only.',
 'reproducibility': 'Hashes bind versions but do not prove independent reproducibility.',
 'report_payload': 'Exported descriptive reports are not scientific gate approvals.',
}
if set(NOTES) != ALL_METHODS:
    raise RuntimeError('Scientific Advisor method inventory drift: review notes before release')


def details(method, view):
    if method not in ALL_METHODS:
        return []
    results = [NOTES[method], 'Scope: verified train-only result; no holdout release or automatic G01–G07 advancement.']
    if view['complete_cases'] < view['train_rows']:
        results.append('Missing rows were excluded for complete-case calculations; potential selection bias should be examined.')
    if method == 'class_balance':
        results.append('Class ratio alone cannot establish whether resampling is justified.')
    if method in ('pearson','spearman','kendall'):
        results.append('Matrix coefficients do not include multiplicity-adjusted hypothesis testing.')
    return results
