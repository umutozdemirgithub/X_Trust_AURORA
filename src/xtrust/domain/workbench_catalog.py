"""Exact subtab actions; route availability is not qualification."""
from .data_intelligence import MODULES_V22
from .engine_inventory import METHODS

# Each entry lists action, required arguments, optional arguments.
HUB = {
    'Local & File Upload': ('import_file', ('format','path'), ('delimiter','sheet')),
    'Cloud & Object Storage': ('import_object', ('format','path','sha256'), ('delimiter','sheet')),
    'Database & Data Warehouse': ('import_sqlite', ('path','table'), ()),
    'Streaming & API Ingestion': ('import_jsonl', ('path','columns'), ()),
    'Strict Schema Definition': ('constraints', ('dataset','schema'), ()),
    'Target & Entity Mapping': ('revise', ('dataset','roles'), ('kinds',)),
    'Constraints & Domain Rules': ('constraints', ('dataset','schema'), ()),
    'Schema Evolution & Breaking Changes': ('compare', ('dataset','other'), ()),
    'Cryptographic Snapshotting': ('snapshot', ('dataset',), ()),
    'Git-like Branching & Tagging': ('reference_move', ('dataset','name'), ('expected_event',)),
    'Time-Travel & Rollback': ('reference_move', ('dataset','name','expected_event'), ()),
    'Upstream Source Tracking': ('upstream', ('dataset',), ()),
    'Transformation Audit Trail': ('lineage_audit', ('dataset',), ()),
    'Downstream Impact Map': ('downstream', ('dataset',), ()),
    'Diff & Delta Comparison': ('compare', ('dataset','other'), ()),
    'Artifact & Run Binding': ('prepare_analysis', ('dataset','kinds','problem','method'), ('seed','validation','test')),
    'Stratified / Random Splits': ('split', ('dataset','kinds','method'), ('seed','validation','test')),
    'Group & Entity-Aware Splits': ('split_group', ('dataset','kinds'), ('seed','validation','test')),
    'Temporal / Rolling Window Splits': ('split_time', ('dataset','kinds'), ('seed','validation','test')),
    'PII & Sensitive Data Detection': ('privacy', ('dataset',), ()),
    'Anonymization & Masking': ('mask', ('dataset','columns'), ()),
    'Licensing & Consent Metadata': ('card', ('dataset','kinds','metadata'), ()),
    'Automated Data Card Generation': ('card', ('dataset','kinds','metadata'), ()),
    'Feature Dictionary': ('card', ('dataset','kinds','metadata'), ()),
    'Domain Tags & Semantic Search': ('search_attached', ('query',), ('limit',)),
    'Quality & Readiness Badges': ('quality', ('dataset',), ()),
}
# Avoid offering actions that could expose another project or release a holdout.
LIMITATIONS = {
    'Holdout Vault':'No release action: independent vault/key segregation required.',
    'Access Control & Encryption':'No release action: key custody and ACL qualification required.',
    'Ingestion & Validation Queue':'Isolated scientific job dispatch not qualified.',
    'Compute & Memory Profiling':'Native scientific worker profiling not qualified.',
    'Real-Time Event Log Stream':'Scientific event transport not qualified.',
    'Smart Advisor Health Checks':'Advisor is read-only and does not authorize work.',
    'Protected Attribute & Proxy Bias':'Dedicated aggregate sensitive-role execution integration required.',
    'Image Resolution & Color Balance':'Verified image-to-project attachment required.',
    'Artifact & Corruption Detection':'Verified image-to-project attachment required.',
}
NOTES = {
    'reference_move':'Project/revision namespaced CAS reference; immutable tagging remains separate.',
    'upstream':'Attached dataset edges only; no cross-project expansion.',
    'downstream':'Attached dataset edges only; no cross-project expansion.',
    'lineage_audit':'Attached dataset lineage only; not a full transformation event audit.',
    'search_attached':'Literal column search only; not semantic embeddings.',
    'import_object':'Materialized object only; no remote cloud session.',
    'import_sqlite':'Materialized SQLite file only; no remote database session.',
    'import_jsonl':'Materialized JSONL batch only; no live stream/API.',
    'prepare_analysis':'Verified legacy G01/G02 route, three-way splits only.',
    'split':'Plan only; not G02 evidence.',
    'split_group':'Plan only; not G02 evidence.',
    'split_time':'Chronological plan only; rolling CV separate.',
    'privacy':'Email-pattern audit only; no PII clearance.',
    'mask':'Redaction only; not anonymization assurance.',
    'card':'Metadata validation only; no consent authorization.',
}

def actions(tab):
    if tab not in {t for m in MODULES_V22 for t in m.tabs}:
        raise ValueError('Unknown architecture tab')
    if tab in METHODS:
        return [{'action':m,'required':['binding','columns'],'optional':['options'],
                 'note':'Verified G01/G02 train-only route; isolation required.'} for m in METHODS[tab]]
    if tab in HUB:
        a,r,o=HUB[tab]
        return [{'action':a,'required':list(r),'optional':list(o),'note':NOTES.get(a,'Project/revision-bound; isolation required.')}]
    return []

def tab_status(tab):
    routes=actions(tab)
    return {'routes':routes,'status':'ROUTED_BLOCKED' if routes else 'NOT_ROUTED',
            'note':LIMITATIONS.get(tab,'Production execution blocked; not a completed operational tab.')}
