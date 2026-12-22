# X-TRUST v1.0.0 PREMIUM — S002 HF02 Integrated Candidate

## Scope
This candidate continues the HF02 source commit `9d939fff8062360b5f30710d7c1dc46bb47774e0`
(the original HF01 baseline `cca54755c33f0d510b147aa603ab93d085f34915` is an ancestor).
It preserves the native PySide6/QML application and AURORA appearance. No Streamlit,
paid API, or CLI-based AI development dependency was introduced.

## Guided flow
1. Create/open a project and explicitly enable Trusted Local Research in Data Hub.
2. Browse or drop a trusted CSV, XLSX or Parquet dataset. Confirm one target,
   at least one feature, the roles and types.
3. Select two distinct public PEMs from separate custodians, or generate **encrypted**
   RSA-3072 local research keys. Choose an existing private local storage parent.
   The application creates a unique child directory and separate validation/test
   PKCS#8 encrypted private keys plus public files. Use different passphrases,
   at least 12 characters each. Save the passphrases independently; do not share
   keys or passphrases with the developer, support, GitHub, or Drive.
4. Select split type, percentages and seed. For group split select exactly one
   group column; for temporal split select one numeric, chronologically ordered
   time column. Seal. The train capsule is the only scientific input.
5. Data Analysis: choose a subtab and method. Role/type suggestions are only
   defaults, not statistical validation; change columns or settings as needed.
   Run the method. The button is visible before the settings and scrollable.
   Batch preview checks the current column selection and compatible form settings,
   not all scientific assumptions. Stop remaining methods stops *future* submissions;
   an already-running job is allowed to finish.
6. Preprocessing: review the train-only audit, blockers and feature pipeline.
   Select problem, CV method, fold count, seed, optional temporal gap and primary
   metric. Save a validated draft. Confirm candidate set and register inner CV.
   Run preregistered CV to see fold aggregates and descriptive Smart Advisor
   comparisons. No champion, G03 approval, or outer holdout access is automatic.

## Design and scientific decisions
- Outer partitioning necessarily occurs before any exploration, in Data Hub.
  Preprocessing is the later inner-fold planning/fit stage.
- Existing fixed numeric median + StandardScaler, categorical most-frequent +
  OneHotEncoder(handle_unknown='ignore') pipeline is now shared by CV and
  final scoring. There is no arbitrary transformation editor or unqualified
  filter/resampling/feature engineering. CV fits each transform on each inner
  training fold only; final scoring fits transforms on all train rows.
- Candidate models are the existing bounded baseline sets (dummy, ridge or
  logistic, random forest). The registered result is not a champion decision.
- The project/revision binding is unchanged. Active sealed datasets can be
  restored by verified identifier within the same project revision. A UI
  view-mode switch with research evidence is session-only; it does not create a
  new revision. Explicitly saving metadata can create a new revision; artifacts
  do not silently migrate to another revision.
- Existing public/private PEM pairs can be checked locally without holdout
  release. New generated keys are always password-encrypted; legacy external
  unencrypted PEMs remain usable only by the explicit compatibility paths.
- Protected final evaluation is accessible only through the existing approval
  route in Expert mode (Artifact & Run Binding). Enter the verified G01–G05
  approval identity, select the test private key, enter its passphrase, and
  explicitly confirm. Password is not serialized into JSON or receipts.
  The original one-time test consumption ledger and G06/G07 chain are retained.
- Windows creation uses a protected NTFS DACL during directory creation, with
  verification by owner/rule SID; only current user, SYSTEM, administrators
  are permitted. POSIX uses private directory/file modes. These verify local
  permissions, not independent custodians, cloud-sync exclusion, adversarial
  path-race immunity, memory wiping, or production OS isolation.
  Windows ACL behavior requires execution on Windows. The user must select
  an offline/private folder; local administrator and backup privileges remain.
- Losing a private key or passphrase makes its encrypted partition inaccessible.
  Do not replace custody keys for an existing sealed vault. Rotation/re-wrapping
  and independent custodian qualification are not implemented in this candidate.
- The existing local one-time ledger is not rollback-resistant storage.
- Full functional acceptance of every feature in the 72 subtabs is NOT
  implied by 72-tab navigation and route-denial smoke.
- AURORA stays on; Dark/Light remain available. The QML smoke and source
  tests use offscreen Qt, not native Windows screen/DPI acceptance.

## Windows testing
Use a fresh extracted ZIP, not the previous HF01/HF02 installation directory.
From the extracted package parent, run:
```powershell
Set-Location -LiteralPath '<extracted folder>\X_TRUST'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\packaging\QUALIFY_HF02_INTEGRATED_WINDOWS.ps1
```
When an existing compatible Python 3.11 virtual environment already contains
the scientific and build dependencies, pass its absolute interpreter path
with `-Python "<existing .venv\Scripts\python.exe>" -SkipInstall`.
The script checks source hashes and runs the full regression, source QML
47-route workload, Windows native build, native EXE smoke and 72-tab access
smoke; it returns the folder containing the evidence. No requirement to
supply real data or private keys. Native Windows testing and repository
synchronization remain pending until evidence is reviewed.

The original project scope exclusions remain excluded / NOT QUALIFIED:
Restricted Token, Active Network Isolation, Child Process Escape Qualification,
Forced Cancellation & Cleanup. No PASS is claimed for these criteria.
