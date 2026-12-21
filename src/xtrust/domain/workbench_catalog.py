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
    'Holdout Vault': ('seal_vault', ('binding','validation_public_pem','test_public_pem'), ()),
    'Access Control & Encryption': ('vault_audit', ('vault',), ()),
    'Ingestion & Validation Queue': ('queue_submit', ('binding',), ('method','columns','options')),
    'Compute & Memory Profiling': ('queue_status', ('job',), ()),
    'Real-Time Event Log Stream': ('queue_events', (), ('cursor',)),
    'Smart Advisor Health Checks': ('advisor_health', (), ()),
    'Protected Attribute & Proxy Bias': ('proxy_association', ('binding','protected','feature'), ('min_group',)),
    'Image Resolution & Color Balance': ('image_import', ('path','sha256'), ()),
    'Artifact & Corruption Detection': ('image_verify', ('image',), ()),

}
# Avoid offering actions that could expose another project or release a holdout.
LIMITATIONS = {}
NOTES = {
    'seal_vault':'Wrapped independent partition keys; legacy full snapshot remains; no release.',
    'vault_audit':'Ciphertext and project binding integrity only; no ACL or key custody qualification.',
    'queue_submit':'Train-capsule fixed-operation subprocess; no OS isolation qualification.',
    'queue_status':'Sampled child RSS and CPU, not native peak attestation.',
    'queue_events':'Session-local event cursor, bounded history.',
    'advisor_health':'Read-only route and gate status; no execution authorization.',
    'proxy_association':'Verified G01/G02 train aggregate, minimum support; no causal conclusion.',
    'image_import':'Project-bound PNG/JPEG structural decode and RGB profile; not forensic authenticity.',
    'image_verify':'Verify project image binding, checksum and decode.',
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

# Read-only views of a verified sealed training projection.
SEALED_HUB_VIEWS = {
    'Strict Schema Definition': 'sealed_schema',
    'Target & Entity Mapping': 'sealed_roles',
    'Cryptographic Snapshotting': 'sealed_snapshot',
    'Upstream Source Tracking': 'sealed_source',
    'Transformation Audit Trail': 'sealed_lineage',
    'Feature Dictionary': 'sealed_dictionary',
    'Quality & Readiness Badges': 'sealed_quality',
    'Holdout Vault': 'sealed_partition_status',
}

def actions(tab):
    if tab not in {t for m in MODULES_V22 for t in m.tabs}:
        raise ValueError('Unknown architecture tab')
    if tab in METHODS:
        return [{'action':m,'required':['binding','columns'],'optional':['options'],
                 'note':'Verified G01/G02 train-only route; isolation required.'} for m in METHODS[tab]] + [
            {'action':'sealed_'+m,'required':['vault','columns'],'optional':['options'],
             'note':'Trusted local train-only asynchronous analysis; no holdout or gate approval.'} for m in METHODS[tab]]
    if tab in HUB:
        a,r,o=HUB[tab]
        routes=[{'action':a,'required':list(r),'optional':list(o),'note':NOTES.get(a,'Project/revision-bound; isolation required.')}]
        if tab in SEALED_HUB_VIEWS:
            routes.append({'action':SEALED_HUB_VIEWS[tab],'required':['vault'],'optional':[], 'note':'Verified sealed train projection metadata only; no holdout release.'})
        if tab=='Artifact & Run Binding':
            routes.append({'action':'sealed_final_evaluate','required':['approval','key_path','confirm'],'optional':[],'note':'One-time final evaluation; absolute external unencrypted PEM key file path, explicit confirm=true. Never paste private key contents.'})
            routes.append({'action':'sealed_archive','required':['artifact'],'optional':[],'note':'Archive scoped final evaluation receipt.'})
            routes.append({'action':'sealed_selection_record','required':['artifact','model'],'optional':[],'note':'Record leading candidate choice; no gate approval.'})
            routes.append({'action':'sealed_approve_prefix','required':['lock_draft','review_sha256','confirm'],'optional':[],'note':'Explicit scoped G01–G05 approval; holdout remains blocked.'})
            routes.append({'action':'sealed_lock_review','required':['lock_draft'],'optional':[],'note':'Revalidate prospective lock evidence; no holdout release.'})
            routes.append({'action':'sealed_lock_draft','required':['selection'],'optional':[],'note':'Bind prospective lock to selection; no holdout release.'})
            routes.append({'action':'sealed_candidate_review','required':['artifact'],'optional':[],'note':'Rank registered inner-CV candidates; no champion approval.'})
            routes.append({'action':'sealed_gate_review','required':['vault'],'optional':['registration','artifact'],'note':'Review G01–G07 evidence without approving gates or releasing holdout.'})
            routes.append({'action':'protocol_draft','required':['binding','problem','method','folds','metrics'],
                           'optional':['seed','gap'],'note':'Train-only inner CV draft, not G03 approval.'})
            routes.extend([
                {'action':'sealed_protocol_draft','required':['vault','problem','method','folds','metrics'],'optional':['seed','gap'],'note':'Sealed train-only draft; no G03 approval.'},
                {'action':'sealed_cv_register','required':['protocol','models','primary_metric'],'optional':[],'note':'Freeze candidate models and primary metric before inner CV; no G03 approval.'},
                {'action':'sealed_cv_read','required':['artifact'],'optional':[],'note':'Read scoped inner-CV aggregate receipt; no champion or holdout access.'}])
        if tab=='Smart Advisor Health Checks':
            routes.append({'action':'sealed_cv_registered_report','required':['artifact'],'optional':[],'note':'Read preregistered aggregate results and advisor; no external holdout.'})
            routes.append({'action':'sealed_cv_advice','required':['artifact'],'optional':[],'note':'Descriptive matched-fold comparisons; no champion or approval.'})
        if tab=='Local & File Upload':
            routes.append({'action':'import_sealed_csv','required':['path','sha256','roles','kinds','method','validation_public_pem','test_public_pem'],
                           'optional':['delimiter','validation','test','seed','sheet'],'note':'Internal sealed ingestion: no plaintext full snapshot persisted; independent custodian public keys required.'})
        if tab=='Ingestion & Validation Queue':
            routes.append({'action':'queue_sealed','required':['vault'],'optional':['method','columns','options'],'note':'Compute on stored train capsule only.'})
            routes.extend([
                {'action':'sealed_cv_run_registered','required':['registration'],'optional':[],'note':'Use only frozen model set, internal evaluation; gate remains closed.'},
                {'action':'sealed_cv_submit','required':['protocol','models'],'optional':[],'note':'Internal evaluation only; public policy remains blocked.'},
                {'action':'sealed_cv_collect','required':['job'],'optional':[],'note':'Persist completed aggregate CV receipt with scoped lineage.'}])
            routes.extend([{'action':name,'required':['job'],'optional':[],'note':'Project-session job control.'} for name in ('queue_status','queue_cancel')])
        return routes
    return []

def tab_status(tab, *, trusted_local=False):
    from xtrust.application.execution_policy import SEALED_LOCAL_ROUTES
    routes=actions(tab)
    for route in routes:
        route['execution_status'] = ('DIAGNOSTIC_AVAILABLE' if tab == 'Smart Advisor Health Checks' and route['action'] == 'advisor_health' else 'BLOCKED')
    if trusted_local is True:
        for route in routes:
            if route['execution_status'] == 'BLOCKED' and (tab, route['action']) in SEALED_LOCAL_ROUTES:
                route['execution_status'] = 'TRUSTED_LOCAL_AVAILABLE'
    return {'routes':routes,'status':'ROUTED_BLOCKED' if routes else 'NOT_ROUTED',
            'note':LIMITATIONS.get(tab,'Production execution blocked; not a completed operational tab.')}
