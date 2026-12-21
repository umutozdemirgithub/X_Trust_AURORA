"""Diagnostic process resource monitoring, not kernel-enforced isolation."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class ResourceBudget:
    rss_bytes: int = 512 * 1024 * 1024
    cpu_seconds: float = 15.0

    def __post_init__(self):
        if type(self.rss_bytes) is not int or self.rss_bytes <= 0:
            raise ValueError('Invalid RSS budget')
        if type(self.cpu_seconds) not in (int, float) or not math.isfinite(self.cpu_seconds) or self.cpu_seconds <= 0:
            raise ValueError('Invalid CPU budget')

    def check(self, rss, cpu):
        if type(rss) is not int or rss < 0 or type(cpu) not in (int, float) or not math.isfinite(cpu) or cpu < 0:
            raise ValueError('Invalid resource sample')
        if rss > self.rss_bytes or cpu > self.cpu_seconds:
            raise RuntimeError('Diagnostic resource budget exceeded')

class ProcessResourceGuard:
    def __init__(self, pid, budget=None):
        import psutil
        self._psutil = psutil
        self._process = psutil.Process(pid)
        self._budget = budget if budget is not None else ResourceBudget()

    def check(self):
        try:
            with self._process.oneshot():
                rss = self._process.memory_info().rss
                times = self._process.cpu_times()
        except self._psutil.NoSuchProcess:
            return False
        self._budget.check(rss, times.user + times.system)
        return True
