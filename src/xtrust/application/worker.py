"""Fixed-operation subprocess boundary; not an OS security sandbox."""
import multiprocessing as mp
import time
from xtrust.application.resource_guard import ProcessResourceGuard
from xtrust.application.execution_policy import ExecutionPolicy, Operation

def _diagnostic(sender):
    try:
        for step in range(1, 101):
            time.sleep(0.05)
            sender.send(step)
    finally:
        sender.close()

def diagnostic_task(token, progress):
    policy = ExecutionPolicy()
    policy.authorize(Operation.DIAGNOSTIC)
    if token.is_set():
        return
    ctx = mp.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_diagnostic, args=(sender,), daemon=True)
    started = False
    last = 0
    heartbeat = time.monotonic()
    try:
        process.start()
        started = True
        sender.close()
        guard = ProcessResourceGuard(process.pid)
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
                value = receiver.recv()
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
            if process.is_alive():
                process.terminate()
                process.join(2)
            if process.is_alive():
                process.kill()
                process.join(2)
            if process.is_alive():
                raise RuntimeError("Worker cleanup failed")
            process.close()
