# S002 — group-aware CV and combined V4 boundary candidate

Parent fc79e7b16264ab6fda706d6f3910322ecf3e2f94 was verified on Windows with
643/643 full and 376/376 focused tests. That evidence is not inherited as
current-commit physical qualification.

## Real internal functionality
- Group splits now carry a capsule-local integer equivalence vector, not
  source group names or raw group values. GroupKFold reconstructs disjoint
  inner folds; legacy group capsules without that vector remain blocked.
- Immutable registration freezes the model set and primary metric for its
  associated inner run. It requires a dummy comparator, validates the
  draft and is tied to project/revision and artifact lineage. This is not
  externally timestamped preregistration or reviewer approval of G03.
- Registered aggregate CV report and descriptive advisor. No model or
  holdout results released. AURORA displays summary metrics and selectable
  plain-text receipts, and clears them on project change. The UI route
  remains disabled by production policy; native visual check pending.

## V4 combined acceptance
- Fixed canonical request/response envelopes, nonce and request hash binding,
  strict allowlist, bounded message size and projected child-process
  evaluation; numerical replay of known synthetic CV inputs at host.
- Frozen guest entry accepts only the exact reconstructed synthetic packet,
  not arbitrary scientific input. A general internal transport evaluator
  exists; production staging explicitly denies before IO.
- Single Windows Sandbox session records read and write observations against
  approved input, unmapped synthetic canary and mapped runtime, child
  observation, guest identity/SID, default route count, actual CV receipt,
  before/after host ACL and runtime hashes, and absence of named Sandbox
  clients after user closure. No external endpoint or real dataset tested.
- Guest reports are not attestation. Missing no-default-route, separate SID
  or specific read/write observations fail or block; no general network,
  restricted-token, child-escape or cancel-cleanup qualification inferred.
- No changes to ExecutionPolicy authorization. G03 not approved, G04–G07
  remain locked. V4 is not a production isolation credential.

## Windows
Run ACCEPT.ps1 -RunIsolationV4 -SyncGitHub in the fresh package. Only after
actual current-commit evidence review may downstream qualification be assessed.
