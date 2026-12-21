"""Qualification evidence shape only; never grants scientific access."""
from dataclasses import dataclass
from enum import Enum


class Probe(str, Enum):
    HOST_READ_DENIED = 'host_read_denied'
    HOST_WRITE_DENIED = 'host_write_denied'
    NETWORK_DENIED = 'network_denied'
    TOKEN_RESTRICTED = 'token_restricted'
    CHILD_ESCAPE_DENIED = 'child_escape_denied'
    APPROVED_INPUT_READ = 'approved_input_read'
    APPROVED_OUTPUT_WRITE = 'approved_output_write'
    CANCEL_CLEANUP = 'cancel_cleanup'


@dataclass(frozen=True)
class Qualification:
    missing: tuple
    failed: tuple
    status: str
    scientific_access: str = 'BLOCKED'


def assess(results: dict) -> Qualification:
    """Validate reported observations, not their authenticity or OS enforcement."""
    if type(results) is not dict or any(type(k) is not str or k not in {p.value for p in Probe}
                                        or type(v) is not bool for k, v in results.items()):
        raise ValueError('Invalid isolation observation')
    missing = tuple(p.value for p in Probe if p.value not in results)
    failed = tuple(p.value for p in Probe if results.get(p.value) is False)
    return Qualification(missing, failed, 'BLOCKED' if missing or failed else 'REVIEW_REQUIRED')
