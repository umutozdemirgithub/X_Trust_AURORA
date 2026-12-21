import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from xtrust.ui.bootstrap import main
    raise SystemExit(main())
