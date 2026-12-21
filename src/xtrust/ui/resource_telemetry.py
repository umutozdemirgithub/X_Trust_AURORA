"""Native resource telemetry, with explicit unavailable values.

The resource monitor performs no network I/O and does not fabricate GPU usage.
"""
import os
import platform
import shutil
import time
from PySide6.QtCore import QObject, Property, Signal, QTimer, Slot


class ResourceTelemetry(QObject):
    changed = Signal()

    def __init__(self, parent=None, interval_ms=1500):
        super().__init__(parent)
        self._cpu = "N/A"
        self._ram = "N/A"
        self._gpu = "N/A"
        self._disk = "N/A"
        self._process = None
        self._reason = "psutil is unavailable"
        try:
            import psutil
            self._process = psutil.Process(os.getpid())
            self._process.cpu_percent(None)
            psutil.cpu_percent(None)
            self._psutil = psutil
            self._reason = ""
        except (ImportError, OSError) as exc:
            self._psutil = None
            self._reason = type(exc).__name__
        self._timer = QTimer(self)
        self._timer.setInterval(max(1000, interval_ms))
        self._timer.timeout.connect(self.refresh)
        self._timer.start()
        self.refresh()

    @Property(str, notify=changed)
    def cpu(self):
        return self._cpu

    @Property(str, notify=changed)
    def ram(self):
        return self._ram

    @Property(str, notify=changed)
    def gpu(self):
        return self._gpu

    @Property(str, notify=changed)
    def disk(self):
        return self._disk

    @Property(str, notify=changed)
    def reason(self):
        return self._reason

    @Slot()
    def refresh(self):
        cpu, ram, gpu, disk = "N/A", "N/A", "N/A", "N/A"
        reason = self._reason
        if self._psutil is not None:
            try:
                cpu = f"{self._psutil.cpu_percent(None):.0f}% host"
                ram = f"{self._psutil.virtual_memory().percent:.0f}% host"
            except (OSError, ValueError) as exc:
                reason = type(exc).__name__
        try:
            drive = os.path.abspath(os.getcwd())
            disk = f"{shutil.disk_usage(drive).free / (1024 ** 3):.1f} GiB free"
        except (OSError, ValueError):
            pass
        # No GPU polling without a correctly installed, vendor-specific provider.
        # N/A is intentional and is never interpreted as 0%.
        values = (cpu, ram, gpu, disk, reason)
        if values != (self._cpu, self._ram, self._gpu, self._disk, self._reason):
            self._cpu, self._ram, self._gpu, self._disk, self._reason = values
            self.changed.emit()
