import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()
    import sys
    if sys.argv[1:]==['--sandbox-science-v4']:
        from xtrust.application.sandbox_science import main
        raise SystemExit(main())
    if sys.argv[1:]==['--sandbox-worker-probe']:
        from xtrust.application.sandbox_worker_probe import main
        raise SystemExit(main())
    if sys.argv[1:]==['--fixed-worker-smoke']:
        import os,secrets
        from pathlib import Path
        from xtrust.application.sandbox_worker_probe import run_probe
        from xtrust.domain.artifacts import canonical_json
        out=os.environ.get('XTRUST_WORKER_SMOKE_RECEIPT')
        if not out:raise SystemExit(2)
        report=run_probe(('XTRUST SYNTHETIC V3 '+secrets.token_hex(16)).encode('ascii'))
        with Path(out).open('xb') as stream:stream.write(canonical_json(report))
        raise SystemExit(0)
    from xtrust.ui.bootstrap import main
    raise SystemExit(main())
