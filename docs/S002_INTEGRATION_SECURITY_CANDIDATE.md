# S002 v2.2 — Project integration and partition-security candidate

Parent: 5295ed497328f20c06a29a95f5caf63677dc919a (HF02).
HF02 independent Windows evidence recorded 323/323 focused, 590/590 full, zero skips, and bounded Sandbox V2 observations. Those results do not qualify the new tree.

## Implemented
- 63 of 72 subtabs have a project workbench action route (26 Hub, 37 Science). All 72 have a status. 47 train-engine methods.
- Public Qt and application entrypoints deny before reading projects, parsing parameters or scientific IO. UI uses the existing AURORA components, exposes required/optional arguments, action selection, and real access-check result; editor/submit becomes available only if independent scientific authorization exists. No bypass switch.
- Internal, tested project workflow: materialized file ingestion, role/schema revision, project/revision attachment, validated three-way plans, legacy verified G01/G02 evidence, immutable binding artifact, train-only parameterized result with binding and SHA-256. Scope rejects other projects, stale revisions, unknown action/tab pair, duplicate JSON keys and unknown parameters. G01 rejects role overlaps and binds actual typed schema.
- Project/revision CAS reference movement and rollback, scoped attached-dataset lineage, literal column search. No remote connector, semantic embedding search, immutable tag UI, or complete transformation audit.
- Mean t interval, normal Anderson-Darling, Q-Q and KDE in parameterized engine; bootstrap now accepts BCa method. Smart Advisor exposes route information, never auto-executes.
- Internal partition packaging outputs feature/target/time training data only, separate AES-GCM validation and test ciphertexts, independent keys and digest manifest. No production release, key persistence, or decrypt API.
- Windows preflight records launcher independently of elevated optional-feature query. Frozen EXE smoke now checks actual QML access-check action and all routed methods remain BLOCKED (Windows execution not run here).

## Non-qualification
Current policy blocks all real scientific requests. Test fixtures exercise pure/internal components, not isolated real user-data processing or 63 completed tabs. Actual 72-tab product completeness remains 0 under the strict qualification definition. The existing legacy snapshot bridge stores the full dataset; partition packaging is not wired into it and must not be adopted as a vault claim. Dedicated isolated ingestion, key custody, ACLs, native process restriction, real network and child-escape tests, independent cleanup verification, publication exports, live connectors, dedicated image and protected-variable workflows, job telemetry and G03–G07 remain open. Full Windows and visual acceptance pending. No access switch supplied.
