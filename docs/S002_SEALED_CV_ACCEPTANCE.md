# S002 sealed training capsule integration

Internal candidate, not an approved science execution environment. A sealed CSV
import stores encrypted outer validation/test partitions and a projected training
capsule. New internal actions create a scoped protocol draft, run a bounded
fixed-operation child process on the capsule, persist an aggregate receipt and
read it back with project/revision/parent checks. The advisor computes descriptive
matched-fold differences against a dummy baseline. No automatic selection,
external holdout evaluation, champion, model serialization or G03 approval.

Regression: dummy, ridge, bounded random forest; MAE, RMSE, R2.
Classification: dummy, logistic regression, bounded random forest; accuracy,
balanced accuracy, macro F1, log loss. Numeric median imputation and standard
scaling, categorical mode imputation and one-hot encoding are fitted only on
each inner train fold. Group CV is rejected until group-scoped capsules exist.
Chronological data requires walk-forward with the declared gap. Duplicate
feature projections across folds, all-missing training features, exact target
copies, unsupported metrics/models, and insufficient class coverage are rejected.

Receipt validation checks request identity, allowed score ranges and recomputed
aggregate summaries. It does not attest the worker or prove individual scores
against an adversarial worker. All public operations still deny before IO.
No changes to the AURORA layout or the production authorization policy.
