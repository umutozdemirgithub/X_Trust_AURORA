# S001-F integrated candidate — local-only, not accepted
Base: S001-E HF01 cc0b43dfc47fb075f2ef6393f88358ff09240ba3, user conditionally approved 2026-12-21. GitHub exact commit returned HTTP 422; Git transport TLS validation failed. No force push, no SSL bypass. Drive candidate/evidence/conditional receipt hashes matched metadata. Full two-source acceptance remains blocked.
Master v2.1 A6–A10 / v2.0 §37–38,48,52–53. F01–F14 are implementation mapping, not specification changes.
- F01/F02: versioned strict canonical JSON project metadata and separately retained SHA-256; malformed/duplicate keys, oversized content, lineage tamper rejected.
- F03/F04: content-addressed metadata checkpoint file, inherited SQLite artifact DAG and exact revision hashes. Full scientific registry/artifacts still open.
- F05/F06: transactional metadata restore, no existing project overwrite, durable checkpoint operation journal; STARTED means unresolved, no automatic replay. No scientific job recovery or auto repair.
- F07/F08: inherited saved revisions and draft autosave; metadata export/restore retains immutable revision identity and draft. Raw data, models, scientific gates and test-consumption ledger NOT exported and never reset by metadata restore.
- F09/F11: dry-run, separate registry restore, no writes on dry-run. Full safe mode, cross-PC signed restore and migration require further implementation.
- F10: fail-closed identity comparator only; not a live sync engine or authentication system. Remote exact SHA not found.
- F12: native Settings & Diagnostics checkpoint UI; same AURORA design, no Aurora off toggle. Synchronous bounded metadata I/O; physical p95 and network-file behavior not qualified.
- F13: existing schema plus checkpoint journal, bounded integrity validation; no destructive migration or rollback implementation.
- F14: Linux source regression, Windows runner includes prior E EXE tests plus frozen checkpoint probe and physical checklist. Windows pending.
All prior risks retained. Scientific execution BLOCKED. Visual target >=9.8 (not measured). No unconditional acceptance, no closure of S001, no scientific engine upgrade.
