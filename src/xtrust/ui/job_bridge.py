"""GUI-thread polling bridge for bounded diagnostic jobs."""
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from xtrust.application.jobs import JobManager
from xtrust.domain.state import JobState

from xtrust.application.worker import diagnostic_task
from xtrust.application.execution_policy import Operation
from pathlib import Path
from uuid import uuid4
from PySide6.QtCore import QStandardPaths

class JobBridge(QObject):
    changed = Signal()

    def __init__(self, parent=None, state=None):
        super().__init__(parent)
        self._state = state
        self._manager = JobManager()
        self._key = ""
        self._audit_message = ""
        self._audit_path = ""
        self._snapshot = None
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self.refresh)

    @Property(str, notify=changed)
    def runId(self):
        return self._key

    @Property(str, notify=changed)
    def status(self):
        return self._snapshot.state.value if self._snapshot else "NOT RUN"

    @Property(int, notify=changed)
    def progress(self):
        return self._snapshot.progress if self._snapshot else 0

    @Property(str, notify=changed)
    def error(self):
        return self._snapshot.error if self._snapshot else ""

    @Property(bool, notify=changed)
    def busy(self):
        return self.status in ("QUEUED", "RUNNING")

    def _publish(self):
        if self._state is not None:
            self._state.update_job(self.status, self.runId, str(self.progress))

    @Slot()
    def refresh(self):
        if not self._key:
            return
        snap = self._manager.snapshot(self._key)
        if snap != self._snapshot:
            self._snapshot = snap
            self._publish()
            self.changed.emit()
        if not self.busy:
            self._timer.stop()

    @Property(str, notify=changed)
    def auditMessage(self):
        return self._audit_message

    @Property(str, notify=changed)
    def auditPath(self):
        return self._audit_path

    @Slot(result=bool)
    def exportAudit(self):
        if self.busy or not self._key:
            return False
        try:
            from xtrust.application.execution_audit import verify_snapshot
            directory = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)) / "diagnostic-audits"
            directory.mkdir(parents=True, exist_ok=True)
            target = directory / ("audit-" + uuid4().hex + ".json")
            digest = self._manager.export_audit(target)
            verify_snapshot(target, digest)
            self._audit_path = str(target)
            self._audit_message = "Verified snapshot SHA-256: " + digest
        except (OSError, ValueError, KeyError) as exc:
            self._audit_path = ""
            self._audit_message = "Audit export failed: " + type(exc).__name__
            self.changed.emit()
            return False
        self.changed.emit()
        return True

    @Slot(result=bool)
    def start(self):
        if self.busy:
            return False
        self._key = self._manager.submit_operation(Operation.DIAGNOSTIC)
        self._snapshot = self._manager.snapshot(self._key)
        self._publish()
        self.changed.emit()
        self._timer.start()
        return True

    @Slot(result=bool)
    def cancel(self):
        if not self.busy:
            return False
        accepted = self._manager.cancel(self._key)
        self.refresh()
        return accepted

    def close(self):
        self._timer.stop()
        self._manager.close()
