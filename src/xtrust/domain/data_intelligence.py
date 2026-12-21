"""S002 v2.2 immutable module specification and fail-closed capability accounting.

A catalog entry is not an implementation claim. Only independently qualified
capabilities may be marked AVAILABLE; nothing here authorizes scientific IO.
"""
from dataclasses import dataclass
from enum import Enum

class Readiness(str, Enum):
    SPECIFIED = 'SPECIFIED'
    IMPLEMENTED_UNQUALIFIED = 'IMPLEMENTED_UNQUALIFIED'
    QUALIFIED_SYNTHETIC = 'QUALIFIED_SYNTHETIC'
    BLOCKED_OS_ISOLATION = 'BLOCKED_OS_ISOLATION'

_DATA = (
 ('Ingestion & Connectors', ('Local & File Upload','Cloud & Object Storage','Database & Data Warehouse','Streaming & API Ingestion')),
 ('Data Contracts', ('Strict Schema Definition','Target & Entity Mapping','Constraints & Domain Rules','Schema Evolution & Breaking Changes')),
 ('Versioning & Immutability', ('Cryptographic Snapshotting','Git-like Branching & Tagging','Diff & Delta Comparison','Time-Travel & Rollback')),
 ('Data Lineage', ('Upstream Source Tracking','Transformation Audit Trail','Downstream Impact Map','Artifact & Run Binding')),
 ('Split Management', ('Stratified / Random Splits','Group & Entity-Aware Splits','Temporal / Rolling Window Splits','Holdout Vault')),
 ('Privacy & Governance', ('PII & Sensitive Data Detection','Anonymization & Masking','Access Control & Encryption','Licensing & Consent Metadata')),
 ('Data Catalog', ('Automated Data Card Generation','Domain Tags & Semantic Search','Feature Dictionary','Quality & Readiness Badges')),
 ('Jobs & Diagnostics', ('Ingestion & Validation Queue','Compute & Memory Profiling','Real-Time Event Log Stream','Smart Advisor Health Checks')),
)
_SCIENCE = (
 ('Schema & Profiling', ('Dataset Topology & Memory','Semantic Type Inference','Cardinality & Uniqueness','Constant / Quasi-Constant Scan')),
 ('Quality Audit', ('Missingness Mechanism','Exact & Fuzzy Duplication','Domain & Business Rule Validation','Encoding & Format Consistency')),
 ('Distribution', ('Robust Summary Statistics','Shape & Tail Behavior','Normality & Goodness-of-Fit','Multimodality & Zero-Inflation')),
 ('Anomaly Lab', ('Univariate Statistical Outliers','Multivariate Structural Anomalies','Density & Distance-Based Detection','Label Noise & Corruption Risk')),
 ('Dependencies', ('Linear & Rank Correlations','Non-Linear & Information Metrics','Multicollinearity Diagnostics','Feature-Target & Interaction Signal')),
 ('Latent Space', ('Linear Subspace (PCA / SVD)','Non-Linear Manifold Projection','Intrinsic Cluster Tendency','Class Separability Metrics')),
 ('Temporal & Signal Analysis', ('Decomposition & Seasonality','Stationarity & Unit Root Tests','Autocorrelation & Spectral Analysis','Temporal Gaps & Regime Shifts')),
 ('Trust & Risk', ('Target & Train-Test Leakage','Class Imbalance & Cost Sensitivity','Covariate / Concept Drift Audit','Protected Attribute & Proxy Bias')),
 ('Unstructured & Multimodal', ('Text Corpus & Token Statistics','Embedding Space & Semantic Drift','Image Resolution & Color Balance','Artifact & Corruption Detection')),
 ('Advisor & Scientific Reporting', ('Automated Hypothesis Generator','Actionable Pipeline Blueprint','Reproducibility Snapshot','Publication-Grade Export')),
)

@dataclass(frozen=True)
class ModuleSpec:
    workspace: str
    title: str
    tabs: tuple[str, ...]
    readiness: Readiness = Readiness.SPECIFIED

    def __post_init__(self):
        if self.workspace not in ('Data Hub','Scientific Data Analysis') or not self.title or len(self.tabs) != 4 or len(set(self.tabs)) != 4:
            raise ValueError('Invalid module specification')

MODULES_V22 = tuple(ModuleSpec('Data Hub', *entry) for entry in _DATA) + tuple(ModuleSpec('Scientific Data Analysis', *entry) for entry in _SCIENCE)

def catalog():
    """Stable serializable 18x4 navigation inventory, not evidence of execution."""
    return tuple({'workspace': m.workspace, 'module': m.title, 'tabs': m.tabs,
                  'readiness': m.readiness.value} for m in MODULES_V22)


def qualification_summary():
    return {'architecture_version': '2.2', 'main_tabs': len(MODULES_V22),
            'sub_tabs': sum(len(m.tabs) for m in MODULES_V22),
            'scientific_access': 'BLOCKED', 'os_isolation_verified': False,
            'implemented_main_tabs': 0, 'implemented_sub_tabs': 0,
            'physical_acceptance': 'PENDING', 'quality_score': None}
