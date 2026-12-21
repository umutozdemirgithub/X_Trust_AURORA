from enum import Enum

class JobState(str, Enum):
    NOT_RUN = "NOT RUN"
    READY = "READY"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class Validity(str, Enum):
    LOCKED = "LOCKED"
    VALID = "VALID"
    STALE = "STALE"
    UNSUPPORTED = "UNSUPPORTED"

class Approval(str, Enum):
    UNAPPROVED = "UNAPPROVED"
    APPROVED = "APPROVED"

_TRANSITIONS = {
    JobState.NOT_RUN: {JobState.READY},
    JobState.READY: {JobState.QUEUED, JobState.CANCELLED},
    JobState.QUEUED: {JobState.RUNNING, JobState.CANCELLED},
    JobState.RUNNING: {JobState.COMPLETED, JobState.FAILED, JobState.CANCELLED},
}

def transition(current: JobState, target: JobState) -> JobState:
    if target not in _TRANSITIONS.get(current, set()):
        raise ValueError("Illegal job transition; retry requires a new run")
    return target

def approve(job: JobState, validity: Validity) -> Approval:
    if job != JobState.COMPLETED or validity != Validity.VALID:
        raise ValueError("Only completed valid artifacts can be approved")
    return Approval.APPROVED
