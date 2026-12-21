"""Bounded, untrusted synthetic evidence decoder; never authorizes execution."""
import hashlib
import json
from dataclasses import dataclass
from xtrust.application.isolation_qualification import Qualification, assess


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate evidence key')
        result[key] = value
    return result


@dataclass(frozen=True)
class Evidence:
    digest: str
    qualification: Qualification


def decode_evidence(payload: bytes, expected_input_sha256: str) -> Evidence:
    if type(payload) is not bytes or not 0 < len(payload) <= 8192:
        raise ValueError('Invalid evidence size')
    if (type(expected_input_sha256) is not str or len(expected_input_sha256) != 64
            or any(c not in '0123456789abcdef' for c in expected_input_sha256)):
        raise ValueError('Invalid expected digest')
    try:
        report = json.loads(payload.decode('utf-8'), object_pairs_hook=_unique)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError('Malformed evidence') from exc
    if (type(report) is not dict or set(report) != {'schema', 'purpose', 'input_sha256', 'observations'}
            or type(report['schema']) is not int or report['schema'] != 1
            or report['purpose'] != 'SYNTHETIC_ONLY'
            or report['input_sha256'] != expected_input_sha256):
        raise ValueError('Evidence contract mismatch')
    return Evidence(hashlib.sha256(payload).hexdigest(), assess(report['observations']))
