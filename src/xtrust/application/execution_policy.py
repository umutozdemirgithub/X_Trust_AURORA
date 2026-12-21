"""Fail-closed foundation policy; no OS isolation is claimed or enabled."""
from dataclasses import dataclass
from enum import Enum
import math

class Operation(str, Enum):
    DIAGNOSTIC = 'diagnostic'
    SCIENTIFIC = 'scientific'

@dataclass(frozen=True)
class ExecutionPolicy:
    timeout_seconds: float = 20.0
    heartbeat_seconds: float = 5.0

    def __post_init__(self):
        for value in (self.timeout_seconds, self.heartbeat_seconds):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError('Invalid execution deadline')
        if self.heartbeat_seconds > self.timeout_seconds:
            raise ValueError('Heartbeat exceeds execution deadline')

    def authorize(self, operation: Operation) -> None:
        if operation is not Operation.DIAGNOSTIC:
            raise PermissionError('Scientific worker disabled pending verified OS isolation')

# Explicit trusted-local research profile, not an OS isolation qualification.
from xtrust.domain.engine_inventory import METHODS

from xtrust.domain.workbench_catalog import SEALED_HUB_VIEWS, HUB

# Explicitly scoped pre-seal staging and independent image operations.
STAGING_ACTIONS = frozenset({"import_object", "import_sqlite", "import_jsonl",
    "constraints", "compare", "reference_move", "downstream", "split",
    "split_group", "split_time", "privacy", "mask", "card", "search_attached",
    "image_import", "image_verify", "proxy_association"})

SEALED_LOCAL_ROUTES = frozenset({
    *SEALED_HUB_VIEWS.items(),
    *((tab, spec[0]) for tab, spec in HUB.items() if spec[0] in STAGING_ACTIONS),
    *((tab, "sealed_" + method) for tab, methods in METHODS.items() for method in methods),
    ('Local & File Upload', 'import_sealed_csv'),
    ('Access Control & Encryption', 'vault_audit'),
    ('Compute & Memory Profiling', 'queue_status'),
    ('Real-Time Event Log Stream', 'queue_events'),
    ('Smart Advisor Health Checks', 'advisor_health'),
    *[('Artifact & Run Binding', a) for a in ('sealed_protocol_draft','sealed_cv_register','sealed_cv_read','sealed_gate_review','sealed_candidate_review','sealed_selection_record','sealed_lock_draft','sealed_lock_review','sealed_approve_prefix','sealed_final_evaluate','sealed_archive')],
    *[('Ingestion & Validation Queue', a) for a in ('queue_sealed','sealed_cv_run_registered','sealed_cv_collect','queue_status','queue_cancel')],
    *[('Smart Advisor Health Checks', a) for a in ('sealed_cv_registered_report','sealed_cv_advice')],
})

def authorize_local_route(tab, action, *, trusted_local=False):
    if trusted_local is True and (tab, action) in SEALED_LOCAL_ROUTES:
        return
    ExecutionPolicy().authorize(Operation.SCIENTIFIC)
