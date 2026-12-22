"""Sequential orchestration through the existing authorized workbench adapter."""
from copy import deepcopy

class BatchRunner:
    def __init__(self, execute, status):
        self.execute, self.status = execute, status
        self.rows = []
        self.tab = ''
        self.job = None
        self.index = 0

    @property
    def running(self):
        return self.index < len(self.rows)

    def start(self, tab, plan):
        if self.running:
            raise ValueError('Batch already running')
        self.tab, self.index, self.job = tab, 0, None
        self.rows = [dict(deepcopy(r), status='PENDING' if r['status']=='READY' else r['status']) for r in plan]
        return self.snapshot()

    def snapshot(self):
        return {'running': self.running, 'rows': deepcopy(self.rows)}

    def stop_pending(self):
        """Stop future submissions; an already running child finishes normally."""
        for row in self.rows[self.index:]:
            if row['status'] == 'PENDING':
                row.update(status='NOT_RUN', message='Stopped by user before submission')
        if self.job is None:
            self.index = len(self.rows)
        return self.snapshot()

    def tick(self):
        if not self.running:
            return self.snapshot()
        row = self.rows[self.index]
        if row['status'] not in ('PENDING', 'RUNNING'):
            self.index += 1
        elif self.job is None:
            response = self.execute(self.tab, row['action'], row['parameters'])
            self.job = (response.get('result') or {}).get('job') if response.get('status') == 'COMPLETED' else None
            if self.job:
                row['status'] = 'RUNNING'
            else:
                row.update(status='FAILED', message=response.get('message', 'Job not submitted'))
                self.index += 1
        else:
            response = self.status(self.job)
            result = response.get('result') or {}
            state = result.get('state') if response.get('status') == 'COMPLETED' else 'FAILED'
            if state not in ('READY', 'QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED'):
                state = 'FAILED'
            if state in ('COMPLETED', 'FAILED', 'CANCELLED'):
                row.update(status=state, result=result.get('result'), message=result.get('error') or response.get('message', ''))
                self.job = None
                self.index += 1
        return self.snapshot()
