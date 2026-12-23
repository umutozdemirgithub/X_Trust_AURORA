"""Fixed-operation train-capsule subprocess, not an OS security sandbox.

The child receives only projected training data and options via bytes, no
registry, holdout ciphertext, keys, callable dispatch or project path.
"""
import json
import multiprocessing as mp
import os
import time
from threading import RLock
from dataclasses import asdict
from .jobs import JobManager
from .resource_guard import ResourceBudget
from .execution_policy import ExecutionPolicy,Operation
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.domain.train_capsule import decode_capsule,analyze_capsule

MAX_REQUEST=16_100_000
MAX_RESPONSE=8_000_000

def _child(channel,ready,body):
    try:
        if not ready.wait(15): return
        if type(body) is not bytes or len(body)>MAX_REQUEST: raise ValueError('Request budget')
        req=json.loads(body)
        if type(req) is not dict or set(req)!={'capsule','sha256','method','columns','options'}: raise ValueError('Request shape')
        raw=req['capsule'].encode('utf-8')
        if req['method']=='__validate__':
            data,_,_=decode_capsule(raw,req['sha256'])
            q=data.quality()
            result={'rows':q['rows'],'missing_count':sum(q['missing'].values()),'duplicate_rows':q['duplicate_rows'],'capsule_sha256':req['sha256']}
        elif req['method']=='__research_internal__':
            from xtrust.domain.research_studio import prepare_request
            from xtrust.domain.research_capsule import run_training_analysis
            if req['columns']: raise ValueError('Research observations are binding-scoped')
            record,_,_,_=prepare_request(raw,req['sha256'],req['options'])
            result=run_training_analysis(raw,req['sha256'],record,req['options']['bindings'])
        elif req['method']=='__cv_internal__':
            from xtrust.domain.capsule_cv import evaluate
            if req['columns']: raise ValueError('CV columns are protocol-bound')
            result=evaluate(raw,req['sha256'],req['options'])
        else:
            result=analyze_capsule(raw,req['sha256'],method=req['method'],columns=req['columns'],options=req['options'])
        packet=canonical_json({'status':'COMPLETED','result':result})
        if len(packet)>MAX_RESPONSE: raise ValueError('Response budget')
        channel.send_bytes(packet)
    except Exception:
        try: channel.send_bytes(b'{"status":"FAILED"}')
        except (OSError,EOFError): pass
    finally: channel.close()

def validate_result(result, raw, sha, method, columns, options):
    """Bind untrusted worker output to the entire submitted request, not just its digest."""
    if method=='__research_internal__':
        from xtrust.domain.research_studio import validate_receipt
        if columns: raise ValueError('Research observations are binding-scoped')
        return validate_receipt(result,raw,sha,options)
    if method=='__cv_internal__':
        from xtrust.domain.capsule_cv import validate_receipt
        if columns: raise ValueError('CV columns are protocol-bound')
        return validate_receipt(result,raw,sha,options)
    data, _, provenance = decode_capsule(raw, sha)
    if type(result) is not dict:
        raise ValueError('Worker result shape')
    if method == '__validate__':
        q = data.quality()
        expected = {'rows': q['rows'], 'missing_count': sum(q['missing'].values()),
                    'duplicate_rows': q['duplicate_rows'], 'capsule_sha256': sha}
        if canonical_json(result) != canonical_json(expected):
            raise ValueError('Worker validation mismatch')
        return
    if set(result) != {'payload', 'sha256'} or type(result['payload']) is not dict:
        raise ValueError('Worker result shape')
    p = result['payload']
    expected = {'version': 1, 'scope': 'TRAIN_CAPSULE_INTERNAL', 'method': method,
                'columns': list(columns), 'options': options if options is not None else {},
                'capsule_sha256': sha, 'train_rows': len(data.rows),
                **{k: provenance[k] for k in ('dataset_hash', 'contract_hash', 'split_hash')}}
    if any(k not in p or canonical_json(p[k]) != canonical_json(v) for k,v in expected.items()):
        raise ValueError('Worker request binding mismatch')
    if type(p.get('complete_cases')) is not int or not 0 <= p['complete_cases'] <= len(data.rows):
        raise ValueError('Worker complete-case count')
    if set(p) != set(expected) | {'complete_cases', 'limitations', 'result'} or digest(canonical_json(p)) != result['sha256']:
        raise ValueError('Worker result integrity')

def _run(raw,sha,method,columns,options,token,progress):
    import psutil
    from xtrust.infrastructure.windows_job import WindowsJob
    from .worker import _cleanup_process
    decode_capsule(raw,sha)
    body=canonical_json({'capsule':raw.decode('utf-8'),'sha256':sha,'method':method,'columns':columns,'options':options})
    if len(body)>MAX_REQUEST: raise ValueError('Request budget')
    if token.is_set(): return None
    ctx=mp.get_context('spawn');parent,child=ctx.Pipe(duplex=False);ready=ctx.Event()
    proc=ctx.Process(target=_child,args=(child,ready,body),daemon=True)
    job=None;started=False;peak=0;cpu=0.;start=time.monotonic()
    budget=ResourceBudget(rss_bytes=1024*1024*1024,cpu_seconds=40.)
    try:
        proc.start();started=True;child.close()
        if os.name=='nt': job=WindowsJob(proc.pid,memory_limit=budget.rss_bytes)
        monitor=psutil.Process(proc.pid)
        # Request bytes are passed at spawn; no blocking request write after release.
        peak=monitor.memory_info().rss
        ready.set();progress(10)
        while True:
            if token.is_set(): return None
            if time.monotonic()-start>60: raise TimeoutError('Capsule worker deadline')
            try:
                with monitor.oneshot():
                    rss=monitor.memory_info().rss;times=monitor.cpu_times()
                cpu=max(cpu,times.user+times.system);peak=max(peak,rss);budget.check(rss,cpu)
            except psutil.NoSuchProcess: pass
            if parent.poll(.05):
                try: packet=parent.recv_bytes(MAX_RESPONSE)
                except EOFError as exc: raise RuntimeError('Worker closed without result') from exc
                obj=json.loads(packet)
                if type(obj) is not dict or set(obj)!={'status','result'} or obj['status']!='COMPLETED':
                    raise RuntimeError('Capsule computation failed')
                result=obj['result']
                validate_result(result,raw,sha,method,columns,options)
                proc.join(3)
                if proc.exitcode!=0: raise RuntimeError('Worker nonclean exit')
                return {'result':result,'profile':{'peak_sampled_rss_bytes':peak,'sampled_cpu_seconds':cpu,
                        'elapsed_seconds':time.monotonic()-start,'windows_job_assigned':job is not None,
                        'note':'Sampled process metrics; not peak attestation or OS isolation.'}}
            if not proc.is_alive(): raise RuntimeError('Worker exited without result')
    finally:
        parent.close();child.close()
        if started:
            try:
                if job is not None:
                    try:
                        if proc.is_alive(): job.terminate()
                    finally: job.close()
            finally: _cleanup_process(proc)

class ProjectedJobQueue:
    """Bounded session queue. All public scientific requests remain denied."""
    def __init__(self):
        self.manager=JobManager(workers=1,capacity=4,history_limit=32)
        self.lock=RLock();self.results={}

    def submit(self,*args,**kwargs):
        ExecutionPolicy().authorize(Operation.SCIENTIFIC)
        return self._submit(*args,**kwargs)

    def _submit(self,raw,sha,method='__validate__',columns=(),options=None):
        decode_capsule(raw,sha)
        from xtrust.domain.engine_inventory import ALL_METHODS
        if method not in ALL_METHODS and method not in ('__validate__','__cv_internal__','__research_internal__'): raise ValueError('Unknown operation')
        if method=='__cv_internal__':
            from xtrust.domain.capsule_cv import verify_request
            if columns: raise ValueError('CV columns are protocol-bound')
            verify_request(raw,sha,options)
        if method=='__research_internal__':
            from xtrust.domain.research_studio import prepare_request
            if columns: raise ValueError('Research observations are binding-scoped')
            prepare_request(raw,sha,options)
        # Freeze mutable request parameters before asynchronous submission.
        columns=json.loads(canonical_json(columns));options=json.loads(canonical_json(options))
        with self.lock:
            slot={}
            def task(token,progress):
                result=_run(raw,sha,method,columns,options,token,progress)
                with self.lock:
                    if result is not None and not token.is_set():
                        self.results[slot['id']]=result
                        while len(self.results)>32:self.results.pop(next(iter(self.results)))
            key=self.manager.submit(task);slot['id']=key
            return key

    def status(self,key):
        from copy import deepcopy
        snap=self.manager.snapshot(key)
        with self.lock:
            return {'job':key,'state':snap.state.name,'progress':snap.progress,'error':snap.error,
                    'profile':deepcopy(self.results.get(key,{}).get('profile')) if snap.state.name=='COMPLETED' else None,
                    'result':deepcopy(self.results.get(key,{}).get('result')) if snap.state.name=='COMPLETED' else None}
    def wait(self,key,timeout=60): self.manager.wait(key,timeout);return self.status(key)
    def cancel(self,key): return self.manager.cancel(key)
    def events(self,cursor):
        rows=self.manager.audit_snapshot()
        if type(cursor) is not int or cursor<0 or (not rows and cursor) or (rows and cursor>rows[-1].sequence):raise ValueError('Invalid cursor')
        if rows and cursor<rows[0].sequence-1:raise OverflowError('Cursor expired')
        return {'events':[asdict(r) for r in rows if r.sequence>cursor],'cursor':rows[-1].sequence if rows else 0}
    def close(self): self.manager.close()
