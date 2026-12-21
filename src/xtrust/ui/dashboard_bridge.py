"""Read-only dashboard projection; never produces simulated scientific output."""
from PySide6.QtCore import QObject, Property, Signal, QTimer, Slot

GATE_NAMES = (
    "G01 · Data Contract", "G02 · Split Plan", "G03 · Protocol",
    "G04 · Champion", "G05 · Final Lock", "G06 · Final Evaluation",
    "G07 · Archive",
)


class DashboardBridge(QObject):
    changed = Signal()

    def __init__(self, state, parent=None):
        super().__init__(parent)
        self._state = state
        self._job_state = "NOT RUN"
        self._mode = "Smart Guided"
        self._module = "Overview"
        self._timer = QTimer(self)
        self._timer.setInterval(300)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()
        self.refresh()

    @Slot()
    def refresh(self):
        snapshot = self._state.snapshot()
        projection = (snapshot["job"], snapshot["mode"], snapshot["module"])
        if projection != (self._job_state, self._mode, self._module):
            self._job_state, self._mode, self._module = projection
            self.changed.emit()

    @Property("QVariantList", constant=True)
    def gates(self):
        return [{"name": name, "status": "NOT RUN", "detail": "No validated gate record"} for name in GATE_NAMES]

    @Property("QVariantList", constant=True)
    def scientificKpis(self):
        return [{"name": label, "value": "—", "detail": "No verified project data"}
                for label in ("Dataset rows", "Features", "Validated runs", "Champion")]

    @Property(str, notify=changed)
    def diagnosticStatus(self):
        return self._job_state

    @Property(str, notify=changed)
    def mode(self):
        return self._mode

    @Property(str, notify=changed)
    def module(self):
        return self._module

    @Property(bool, constant=True)
    def hasScientificData(self):
        return False
