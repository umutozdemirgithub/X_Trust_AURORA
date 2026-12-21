# S002 V2.2 combined acceptance candidate — not a final release
## Verified previous tree
- Parent 14ace95dd3c49d03a11af913aef80a1834842525: Windows 625/625 full, 358/358 focused, EXE build and smoke passed; 72 QML tabs traversed, actions remain blocked. GitHub parent commit confirmed by readback.
- User explicitly reported successful app open, AURORA appearance, dark/light, Data Hub/Data Analysis tab navigation and normal close on 2026-12-21. This is user-reported visual acceptance, not full scientific operation acceptance.
- Windows Sandbox V3 fixed synthetic guest receipt independently decoded: expected 60 train rows, median 29.5, Windows Job assignment reported; 22.344 s elapsed. Recovery host-control and runtime-manifest bytes match original acceptance archive. This is not unrestricted OS attestation.
- Parent original acceptance archive SHA256 c50cff2addbbb78819b10d3b1e95bc45fa3b9e0f3936a7eafaca1fed96ea3020; recovered receipt ZIP SHA256 7637c2c4917e4c60c16348960fdec4986873fe77dbfad94cec571f4a7ad60701.
- Admin preflight reported feature Enabled, launcher present. Host ACL output showed additional modify-capable SIDs on existing mapped folders; no broad ACL qualification. Sandbox config showed read-only input/runtime and writable output; network disabled in configuration only. V2 guest reported admin=true, so restricted token is not qualified.
## Current changes
- Bounded host read uses verified open-handle file length + 1, retaining upper bound and post-read checks. Three new regression tests.
- Fresh acceptance workspace creation uses protected DACL (current user, SYSTEM, Administrators), not changes to existing folders. Recursive ACL check before and after V3 for runtime and stage, with unknown SID rejection and entry budget. Native disposable ACL self-test is required before build. Parent directory rename/delete privileges, time-of-check/time-of-use races, administrator/SYSTEM trust and effective token semantics remain open.
- Wait for guest receipt (3 minute deadline) before prompting for manual closure. No automatic authorization.
- New local focused tests 361 total/359 pass/2 PyArrow skips, no fail/error. Linux full suite 618 total/596 pass/12 skips/4 fails/6 errors; failure/error identities match parent. Native PowerShell, new EXE and ACL self-test must run in Windows. Expected Windows 628 total and 361 focused.
## Remain blocked
72 routed tabs do not imply operational tab completion, real-data workflow and science access remain blocked; G03 draft, G04-G07 locked. Restricted token, native network denial, child escape, cancellation cleanup, independent termination review, custody and release policy remain open. No production release, no complete final acceptance. No paid API or Codex/Antigravity CLI.
