"""GUI-thread polling bridge for bounded diagnostic jobs."""
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from xtrust.application.jobs import JobManager
from xtrust.domain.state import JobState

def diagnostic_task(token, progress):
    for step in range(1, 101):
        if token.wait(0.05):
            return
        progress(step)

class JobBridge(QObject):
    changed = Signal()

    def __init__(self, parent=None, state=None):
        super().__init__(parent)
        self._state = state
        self._manager = JobManager()
        self._key = ""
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
            self._state.update("job", self.status)
            self._state.update("run_id", self.runId)
            self._state.update("progress", str(self.progress))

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

    @Slot(result=bool)
    def start(self):
        if self.busy:
            return False
        self._key = self._manager.submit(diagnostic_task)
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
