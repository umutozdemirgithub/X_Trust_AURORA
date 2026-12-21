# X-TRUST S002 HF01 continuation — acceptance contract

Base source: `cca54755c33f0d510b147aa603ab93d085f34915` from the supplied Git bundle.
This source commit could **not** be fetched from the connected GitHub repository at review time.
GitHub `main` was instead `4310eee005a2d3be29d52f19a1e53130a539880d`.
Do **not** force push or assume branches can be safely merged.

## Delivered code

- Verified train-only (receipt digest checked) CSV table, PNG, SVG and scientific multi-page PDF exports.
- Read-only results; no raw test/validation records, private key material, gates or approvals exported.
- Create-only exports; no overwrites. Spreadsheet-formula-like cells are quoted as text.
- Interactive QML plot zoom, mouse-wheel zoom, drag/pan, hover values, reset and interactive full-screen preview.
- Additional method-specific series and 47/47 cautionary Smart Advisor method notes.
- UI replaces obsolete disabled report controls with explicit instructions.
- New unit tests, static routing checks and one-command Windows qualification script.

## Known limits / no inflated acceptance

- A receipt SHA-256 is an integrity check, **not** an independent signature or external authenticity guarantee.
- Only verified *TRAIN_CAPSULE_INTERNAL* receipts are eligible; no synthetic demo export as verified research.
- A 72-tab catalog/route check is not the same as 72 successful interactive workflows.
- 47 routes in the catalog do not establish 47 complete Qt route executions.
- The source-driven QML additions have not been physically tested on Windows in the current environment.
- Parquet cannot be executed locally without the unavailable PyArrow package.
- Local PEM custodian files remain unencrypted; user must keep keys off public/shared drives and restrict ACLs.
- Cloud and streaming connections remain materialized local-file adapters.
- Restricted Token, Active Network Isolation, Child Process Escape Qualification and Forced Cancellation & Cleanup are out of S002 scope; **not PASS**.
- Production authorization, Holdout Vault and G01–G07 behavior have not been relaxed.

## Windows qualification

In a clean extraction of the ZIP, from Windows PowerShell 5.1:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\packaging\QUALIFY_HF01_COMPLETE_WINDOWS.ps1"
```

For custodian ACL inspection append `-CustodianDirectory "C:\...\keys"`.

After automated logs pass, record **physical** results separately for: file browsing and drag/drop, CSV/XLSX/Parquet, worksheet selection, schema/role mapping, four split methods and custody-key permissions; every scientific route used by the interface; copy/CSV/PNG/SVG/PDF; hover/wheel zoom/pan/reset/full screen; all 72 subtabs, desktop theme and 100/125/150/200% scaling; asynchronous error/cancel behavior; Holdout Vault and G01–G07 denial/approval isolation; EXE startup and extended-operation stability.

Do not call HF01 COMPLETE or synchronize the final repositories until physical acceptance is explicitly recorded against this source commit and ZIP SHA-256. Publish to a new branch/PR without overwriting the diverged GitHub `main`, then archive precisely the matching artifact in Google Drive with a new checksum/commit receipt.
