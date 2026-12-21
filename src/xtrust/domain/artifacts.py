import hashlib
import json
from dataclasses import dataclass

def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()

def canonical_json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")

@dataclass(frozen=True)
class Artifact:
    content_hash: str
    dependencies: tuple[str, ...]

    def __post_init__(self):
        for value in (self.content_hash, *self.dependencies):
            if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("Invalid SHA-256")

def affected(artifacts: tuple[Artifact, ...], changed: set[str]) -> set[str]:
    invalid = set(changed)
    while True:
        new = invalid | {a.content_hash for a in artifacts if invalid.intersection(a.dependencies)}
        if new == invalid:
            return invalid
        invalid = new
