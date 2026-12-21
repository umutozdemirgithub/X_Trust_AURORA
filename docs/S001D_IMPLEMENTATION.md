# S001-D HF02 R02 — integrated foundation candidate

Not accepted. Based on HF02 R01 fd2ae9e530a93fbd62b12a54c03e3a87b81b6c39.
- D01–D04: local project center, project/session state, SQLite, immutable metadata revisions. Artifact insertion, history/head publication, and draft disposition share a transaction; stale writes and failures roll back.
- D05: metadata lineage checks both payload parents and registry edges; checks all ancestors and ordinals on open. Scientific DAG exists separately, not attached to project; no scientific permissions granted.
- D06: read-only G01 navigation when project loaded; all seven gates remain NOT RUN.
- D07–D08: persistent working mode and mode-specific prerequisite advice, not execution or model recommendations.
- D09: restore selected revision as a new revision; pending draft requires an explicit save/discard.
- D10: name draft autosave on each user edit, checksum plus base revision, recovery after restart, independent per project. Mode change preserves draft. One active editor per project recommended; simultaneous edits to the same base are last-writer-wins. No draft is a validated scientific artifact.
- D11: fail-closed integrity checks on revision and draft operations. Not an OS security boundary or protection against arbitrary SQL writers who recompute hashes.
- D12: Windows build, physical qualification, latency and user acceptance still required. Keep all C/D open risks including 9.8+ quality, full DPI matrix, GPU telemetry, OS isolation, scientific provenance/exports, cancellation, cold startup, second-PC restore and remote byte verification.

Use the new package in a separate source folder. Existing metadata databases are migrated additively by creating the draft table. No scientific data is read or written by these features. Do not independently run the older R01 package.
