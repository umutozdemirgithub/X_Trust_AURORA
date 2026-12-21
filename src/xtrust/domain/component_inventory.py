"""Exact capacity map; components are not completed operational tabs."""
from .data_intelligence import MODULES_V22
from .engine_inventory import METHODS
HUB_COMPONENTS={
 'Local & File Upload':('guarded CSV/XLSX/Parquet decoders',),
 'Cloud & Object Storage':('materialized object checksum adapter; no remote client',),
 'Database & Data Warehouse':('bounded materialized SQLite table decoder; no live connector',),
 'Streaming & API Ingestion':('bounded JSONL event-batch decoder; no live stream',),
 'Strict Schema Definition':('constraint validator',),
 'Target & Entity Mapping':('role and schema binding',),
 'Constraints & Domain Rules':('constraint validator',),
 'Schema Evolution & Breaking Changes':('column and role delta',),
 'Cryptographic Snapshotting':('content-addressed dataset registry',),
 'Git-like Branching & Tagging':('atomic version references and immutable tags',),
 'Diff & Delta Comparison':('snapshot row multiset delta',),
 'Time-Travel & Rollback':('append-only reference move',),
 'Upstream Source Tracking':('artifact upstream trace',),
 'Transformation Audit Trail':('append-only reference events',),
 'Downstream Impact Map':('artifact downstream trace',),
 'Artifact & Run Binding':('hashed run parameter binding',),
 'Stratified / Random Splits':('deterministic split plan',),
 'Group & Entity-Aware Splits':('group-exclusive split plan',),
 'Temporal / Rolling Window Splits':('chronological split and train-only expanding folds',),
 'Holdout Vault':('AES-GCM encryption envelope only',),
 'PII & Sensitive Data Detection':('email pattern audit',),
 'Anonymization & Masking':('column redaction',),
 'Access Control & Encryption':('AES-GCM envelope only',),
 'Licensing & Consent Metadata':('consent metadata validation',),
 'Automated Data Card Generation':('data card',),
 'Domain Tags & Semantic Search':('bounded keyword/tag search (not embeddings)',),
 'Feature Dictionary':('data card column dictionary',),
 'Quality & Readiness Badges':('data quality profile',),
 'Ingestion & Validation Queue':('guarded asynchronous validation job lifecycle',),
 'Compute & Memory Profiling':('validation elapsed time and payload bytes; not RSS',),
 'Real-Time Event Log Stream':('bounded job event cursor polling',),
 'Smart Advisor Health Checks':('component status health summary',),
}
SPECIAL_SCIENCE={
 'Protected Attribute & Proxy Bias':('aggregate protected association; minimum cell support',),
 'Image Resolution & Color Balance':('bounded PNG/JPEG decoder and RGB profile',),
 'Artifact & Corruption Detection':('image structural and expected digest validation',),
}
def component_inventory():
    return tuple({'workspace':m.workspace,'module':m.title,'tab':tab,
        'components':list((HUB_COMPONENTS if m.workspace=='Data Hub' else METHODS).get(tab,())+SPECIAL_SCIENCE.get(tab,())),
        'production_access':'BLOCKED','operational_tab_complete':False}
        for m in MODULES_V22 for tab in m.tabs)
