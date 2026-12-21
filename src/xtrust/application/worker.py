"""Fixed-operation subprocess boundary; not an OS security sandbox."""
import multiprocessing as mp
import time
import os
from xtrust.infrastructure.windows_job import WindowsJob
from xtrust.application.resource_guard import ProcessResourceGuard
from xtrust.application.execution_policy import ExecutionPolicy, Operation

def _diagnostic(sender, release):
    try:
        if not release.wait(10):
            return
        for step in range(1, 101):
            time.sleep(0.05)
            sender.send_bytes(bytes((step,)))
    finally:
        sender.close()

def diagnostic_task(token, progress):
    policy = ExecutionPolicy()
    policy.authorize(Operation.DIAGNOSTIC)
    if token.is_set():
        return
    ctx = mp.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    release = ctx.Event()
    process = ctx.Process(target=_diagnostic, args=(sender, release), daemon=True)
    job = None
    started = False
    last = 0
    heartbeat = time.monotonic()
    try:
        process.start()
        started = True
        sender.close()
        if os.name == "nt":
            job = WindowsJob(process.pid)
        guard = ProcessResourceGuard(process.pid)
        release.set()
        heartbeat = time.monotonic()
        deadline = heartbeat + policy.timeout_seconds
        while last < 100:
            if token.wait(0.02):
                return
            if time.monotonic() > deadline:
                raise TimeoutError("Diagnostic worker timeout")
            if time.monotonic() - heartbeat > policy.heartbeat_seconds:
                raise TimeoutError("Diagnostic worker heartbeat timeout")
            guard.check()
            if receiver.poll(0.05):
                try:
                    message = receiver.recv_bytes(maxlength=1)
                    value = message[0] if len(message) == 1 else None
                except EOFError as exc:
                    raise RuntimeError("Worker pipe closed prematurely") from exc
                if type(value) is not int or value != last + 1:
                    raise RuntimeError("Invalid worker progress")
                heartbeat = time.monotonic()
                last = value
                progress(value)
            elif not process.is_alive():
                raise RuntimeError("Worker exited prematurely")
        process.join(2)
        if process.exitcode != 0:
            raise RuntimeError("Worker did not exit cleanly")
    finally:
        sender.close()
        receiver.close()
        if started:
            try:
                if job is not None:
                    try:
                        if process.is_alive():
                            job.terminate()
                    finally:
                        job.close()
            finally:
                _cleanup_process(process)

def _cleanup_process(process):
    if process.is_alive():
        process.terminate()
        process.join(2)
    if process.is_alive():
        process.kill()
        process.join(2)
    if process.is_alive():
        raise RuntimeError("Worker cleanup failed")
    process.close()
