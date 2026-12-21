# Scientific isolation qualification — OPEN
The observation contract is not a sandbox or an authorization mechanism.
Use a disposable Windows test environment and synthetic canary files only.
A future native isolation backend must demonstrate denied reads and writes outside
approved directories, denied network access, restricted token, denied child escape,
positive approved input/output controls and cancellation cleanup. Record actual
process identity, OS build, backend configuration, exit status and raw observations.
A complete self-reported observation set requires independent review; it cannot
unlock scientific execution. No native backend or Windows probe is implemented here.
