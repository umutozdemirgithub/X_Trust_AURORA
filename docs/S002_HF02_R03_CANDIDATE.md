# X-TRUST S002 HF02-R03 — integrated candidate (NOT FINAL ACCEPTANCE)

## Provenance
- Baseline: `6b278b9e050cec4399d0011b5902cceb194f0df7`.
- Uploaded baseline Git Bundle: verified complete using `git bundle verify`; HEAD SHA matched exactly.
- Previous log states `120 passed` (historical log, not independently reproduced at baseline).
- Current development is a **descendant** of the verified baseline, not a project restart.
- User-specified GitHub `X_Trust_FINAL` did **not** contain baseline SHA when checked through authenticated GitHub on 2026-12-22. The remote is deliberately not overwritten.

## Scope delivered in source
1. Causal temporal feature projection (lag, rolling mean/median/population standard deviation/min/max), integer horizons, fold train histories, optional authenticated group equivalence and strict timestamp validation. Validation/test observations never become history. Missing early lags are represented as NaN, then fitted imputation occurs inside each fold.
2. Immutable, hash-identified temporal policy embedded in the existing preregistration and CV evaluation path. Horizon purging, temporal split and numeric feature role are checked. Temporal final scoring uses the existing protected one-time test reader, with all engineered histories computed from train only.
3. Unfitted Advanced Preprocessing Studio policy validation and advisor. Existing filter/wrapper/embedded selection and per-column strategies preserved. Dynamic stage ordering, feature expansion validation, gate-safe output, QML control integration.
4. Scientific plot presentation shows preview downsampling provenance and consistent 300/600 DPI PNG and vector SVG/PDF from verified receipts. Export axes/legends/grid improved. Scientific CSV export and read-only receipt rendering retained.
5. Candidate tests cover chronology, groups, horizon, holdout boundaries, policy identity, preregistered temporal CV, and Studio rejection behavior.

## Scientific limitations and open work
- Rolling statistics use strictly previous **training-fold rows**. For the same evaluation fold, no rolling update from validation/test values is permitted. This is a deliberate, conservative forecasting assumption. Forecast features that become known only in future must not be supplied as contemporaneous exogenous variables.
- The current temporal group path accepts authenticated group identifiers, but the existing capsule contract does not combine group and temporal split metadata. Group-scoped temporal final evaluation is therefore **not fully integrated**. Temporal + group compound partitions require an explicit versioned capsule contract before production activation.
- Plot rendering may deterministically sample to at most 512 verified points. Any sampling is identified in the view/export, and is not a substitute for full-resolution analysis.
- Some 72 subtabs are architecture routes with fail-closed functionality rather than fully operational scientific features. Navigation checks are not equivalent to functional qualification.
- This candidate does not validate QML on Windows, native EXE, native OS sandbox isolation, restricted tokens, network blocking, child-process containment, user physical tests, or 9.8/10 measured quality. All remain PENDING.
- Prior 806/806 and 47/47 are historical user-supplied claims; they are not reclassified as new results.
- GitHub and Google Drive source synchronization not yet performed; target remote ancestry must be reviewed before publishing. Never force-push.

## Acceptance gates
- Evidence status: **DEVELOPMENT_CANDIDATE / CONDITIONALLY REVIEWABLE**.
- No G01–G07 gate is approved automatically; no holdout is opened by preview/plan/export.
- Full Windows regression, runtime QML route probe, native build, 72-tab navigation probe and independent physical checklist are mandatory.
- Windows isolation cannot be marked PASS by a feature-installed check, sandbox launch, or a synthetic worker receipt alone.
