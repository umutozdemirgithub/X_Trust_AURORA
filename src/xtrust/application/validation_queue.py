"""Bounded validation task lifecycle using existing JobManager; production remains gated."""
from threading import RLock
from time import perf_counter_ns
from .jobs import JobManager
from .execution_policy import ExecutionPolicy,Operation
from xtrust.domain.dataset import Dataset
from xtrust.domain.artifacts import canonical_json

class ValidationQueue:
    def __init__(self):
        self._manager=JobManager(workers=1,capacity=4,history_limit=32)
        self._results={}
        self._lock=RLock()

    def submit(self,data):
        ExecutionPolicy().authorize(Operation.SCIENTIFIC)
        return self._submit_internal(data)

    def _submit_internal(self,data):
        if type(data) is not Dataset: raise ValueError('Dataset required')
        # Job results contain counts and resource measurements, no raw cell values.
        with self._lock:
            slot={}
            def task(token,progress):
                start=perf_counter_ns()
                if token.is_set(): return
                q=data.quality()
                progress(85)
                measured={'elapsed_ns':perf_counter_ns()-start,'canonical_bytes':len(canonical_json(data.rows)),
                    'rows':q['rows'],'missing_count':sum(q['missing'].values()),'duplicates':q['duplicate_rows'],
                    'dataset_hash':data.version_hash,'note':'Payload size, not native RSS; validation only.'}
                with self._lock:
                    if not token.is_set():
                        self._results[slot['id']]=measured
                        while len(self._results)>32: self._results.pop(next(iter(self._results)))
            key=self._manager.submit(task);slot['id']=key
            return key

    def wait(self,key,timeout=None):
        snap=self._manager.wait(key,timeout)
        with self._lock:
            return {'state':snap.state.name,'progress':snap.progress,
                    'result':dict(self._results[key]) if snap.state.name=='COMPLETED' and key in self._results else None}

    def events(self,cursor=0):
        records=self._manager.audit_snapshot()
        if type(cursor) is not int or cursor<0 or (records and cursor>records[-1].sequence) or (not records and cursor):
            raise ValueError('Invalid cursor')
        if records and cursor<records[0].sequence-1: raise OverflowError('Event history expired')
        return tuple(r for r in records if r.sequence>cursor)

    def health(self):
        from xtrust.domain.component_inventory import component_inventory
        rows=component_inventory()
        return {'tabs':len(rows),'partial_component_tabs':sum(bool(r['components']) for r in rows),
                'scientific_access':'BLOCKED','operational_tabs':0}

    def cancel(self,key): return self._manager.cancel(key)
    def close(self): self._manager.close()
