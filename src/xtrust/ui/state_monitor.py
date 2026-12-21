from PySide6.QtCore import QObject, Property, Signal, QTimer, Slot

class StateMonitor(QObject):
    changed = Signal()

    def __init__(self, state, parent=None):
        super().__init__(parent)
        self._state = state
        self._summary = ""
        self._history = ""
        self.refresh()
        self._timer = QTimer(self)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()

    @Property(str, notify=changed)
    def summary(self):
        return self._summary

    @Property(str, notify=changed)
    def history(self):
        return self._history

    @Slot()
    def refresh(self):
        values, events = self._state.monitor()
        summary = " | ".join(values[k] for k in ("module", "mode", "job", "progress"))
        history = "\n".join(f"#{e.sequence} {e.topic}: {e.value}" for e in events[-4:]) or "No events"
        if (summary, history) != (self._summary, self._history):
            self._summary, self._history = summary, history
            self.changed.emit()
