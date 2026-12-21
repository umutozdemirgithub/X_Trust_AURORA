"""Windows diagnostic process containment; not a security sandbox."""
import os
import ctypes as c
from ctypes import wintypes as w


class BasicLimits(c.Structure):
    _fields_ = [('PerProcessUserTimeLimit', c.c_longlong),
                ('PerJobUserTimeLimit', c.c_longlong), ('LimitFlags', w.DWORD),
                ('MinimumWorkingSetSize', c.c_size_t), ('MaximumWorkingSetSize', c.c_size_t),
                ('ActiveProcessLimit', w.DWORD), ('Affinity', c.c_size_t),
                ('PriorityClass', w.DWORD), ('SchedulingClass', w.DWORD)]


class IoCounters(c.Structure):
    _fields_ = [(name, c.c_ulonglong) for name in ('ReadOperationCount', 'WriteOperationCount',
                'OtherOperationCount', 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]


class ExtendedLimits(c.Structure):
    _fields_ = [('BasicLimitInformation', BasicLimits), ('IoInfo', IoCounters),
                ('ProcessMemoryLimit', c.c_size_t), ('JobMemoryLimit', c.c_size_t),
                ('PeakProcessMemoryUsed', c.c_size_t), ('PeakJobMemoryUsed', c.c_size_t)]


class WindowsJob:
    def __init__(self, pid, memory_limit=512*1024*1024):
        if os.name != 'nt':
            raise OSError('Windows Job Objects unavailable')
        if type(pid) is not int or pid <= 0 or type(memory_limit) is not int or memory_limit <= 0:
            raise ValueError('Invalid job parameters')
        k = c.WinDLL('kernel32', use_last_error=True)
        self._k = k
        for name, args, result in (
            ('CreateJobObjectW', [c.c_void_p, w.LPCWSTR], w.HANDLE),
            ('SetInformationJobObject', [w.HANDLE, c.c_int, c.c_void_p, w.DWORD], w.BOOL),
            ('OpenProcess', [w.DWORD, w.BOOL, w.DWORD], w.HANDLE),
            ('AssignProcessToJobObject', [w.HANDLE, w.HANDLE], w.BOOL),
            ('TerminateJobObject', [w.HANDLE, w.UINT], w.BOOL),
            ('CloseHandle', [w.HANDLE], w.BOOL)):
            fn = getattr(k, name); fn.argtypes = args; fn.restype = result
        self._handle = k.CreateJobObjectW(None, None)
        if not self._handle:
            raise c.WinError(c.get_last_error())
        try:
            limits = ExtendedLimits()
            # KILL_ON_JOB_CLOSE | JOB_MEMORY | ACTIVE_PROCESS (one diagnostic child)
            limits.BasicLimitInformation.LimitFlags = 0x2000 | 0x200 | 0x8
            limits.BasicLimitInformation.ActiveProcessLimit = 1
            limits.JobMemoryLimit = memory_limit
            if not k.SetInformationJobObject(self._handle, 9, c.byref(limits), c.sizeof(limits)):
                raise c.WinError(c.get_last_error())
            process = k.OpenProcess(0x0100 | 0x0001, False, pid)
            if not process:
                raise c.WinError(c.get_last_error())
            try:
                if not k.AssignProcessToJobObject(self._handle, process):
                    raise c.WinError(c.get_last_error())
            finally:
                k.CloseHandle(process)
        except BaseException:
            self.close()
            raise

    def terminate(self):
        """Explicitly terminate contained processes with a nonzero exit code."""
        if not self._handle:
            raise RuntimeError("Job already closed")
        if not self._k.TerminateJobObject(self._handle, 1):
            raise c.WinError(c.get_last_error())

    def close(self):
        if self._handle:
            if not self._k.CloseHandle(self._handle):
                raise c.WinError(c.get_last_error())
            self._handle = None
