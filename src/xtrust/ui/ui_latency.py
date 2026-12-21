"""Programmatic module-navigation-to-frame probe, not physical click-to-paint latency."""
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter
from PySide6.QtCore import QObject, QTimer, Qt, Slot
from xtrust.navigation import MODULES


class UiFrameProbe(QObject):
    def __init__(self, window, bridge, app, receipt, samples=40):
        super().__init__(window)
        self.window, self.bridge, self.app = window, bridge, app
        self.receipt = Path(receipt)
        self.samples = samples
        self.durations = []
        self.started = None
        self.next_index = 0
        self.timed_out = False
        window.frameSwapped.connect(self.on_frame, Qt.QueuedConnection)
        QTimer.singleShot(250, self.step)
        QTimer.singleShot(20000, self.timeout)

    @Slot()
    def step(self):
        if self.next_index >= self.samples:
            self.finish()
            return
        target = MODULES[(self.next_index + 1) % len(MODULES)]
        self.started = perf_counter()
        self.bridge.navigate(target)
        self.window.update()

    @Slot()
    def on_frame(self):
        if self.started is None:
            return
        duration = (perf_counter() - self.started) * 1000
        self.durations.append(duration)
        self.started = None
        self.next_index += 1
        QTimer.singleShot(40, self.step)

    @Slot()
    def timeout(self):
        if self.next_index < self.samples:
            self.timed_out = True
            self.finish()

    def finish(self):
        values = sorted(self.durations)
        n = len(values)
        p95 = values[max(0, math.ceil(0.95 * n) - 1)] if n else None
        report = {
            "metric": "programmatic_navigation_to_frameSwapped_ms",
            "not_equivalent_to": "physical_click_to_paint_ms",
            "sample_target": self.samples,
            "sample_count": n,
            "p95_ms": p95,
            "median_ms": median(values) if n else None,
            "maximum_ms": max(values) if n else None,
            "timeout": self.timed_out,
            "status": "MEASURED_PROXY_ONLY" if n == self.samples else "BLOCKED",
            "physical_ui_latency_acceptance": "PENDING",
        }
        self.receipt.parent.mkdir(parents=True, exist_ok=True)
        self.receipt.write_text(json.dumps(report, indent=2), encoding="utf-8")
        self.app.quit()
