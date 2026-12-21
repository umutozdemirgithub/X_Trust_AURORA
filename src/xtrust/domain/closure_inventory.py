"""Explicit synthetic coverage inventory; never grants production access."""
from .data_intelligence import MODULES_V22

# Only exact, bounded demonstrations are listed; a demo is not a completed tab.
DEMOS = {
 ('Data Contracts', 'Strict Schema Definition'): ('Strict schema check',),
 ('Data Contracts', 'Schema Evolution & Breaking Changes'): ('Schema delta',),
 ('Data Lineage', 'Transformation Audit Trail'): ('Audit hash chain',),
 ('Versioning & Immutability', 'Cryptographic Snapshotting'): ('Snapshot hash',),
 ('Versioning & Immutability', 'Diff & Delta Comparison'): ('Snapshot diff',),
 ('Data Catalog', 'Feature Dictionary'): ('Feature dictionary',),
 ('Data Catalog', 'Automated Data Card Generation'): ('Synthetic data card',),
 ('Quality Audit', 'Missingness Mechanism'): ('Missingness',),
 ('Anomaly Lab', 'Multivariate Structural Anomalies'): ('Isolation Forest',),
 ('Anomaly Lab', 'Density & Distance-Based Detection'): ('LOF',),
 ('Dependencies', 'Non-Linear & Information Metrics'): ('Mutual information',),
 ('Latent Space', 'Non-Linear Manifold Projection'): ('t-SNE',),
 ('Temporal & Signal Analysis', 'Decomposition & Seasonality'): ('Seasonality', 'Trend'),
 ('Temporal & Signal Analysis', 'Autocorrelation & Spectral Analysis'): ('Morlet CWT',),
 ('Trust & Risk', 'Covariate / Concept Drift Audit'): ('Mean drift', 'KS drift'),
 ('Trust & Risk', 'Protected Attribute & Proxy Bias'): ('Fairness rates',),
}

def coverage_inventory():
    return tuple(dict(workspace=m.workspace, module=m.title, tab=t,
                      demonstrations=DEMOS.get((m.title,t), ()),
                      status='SYNTHETIC_PARTIAL' if (m.title,t) in DEMOS else 'NOT_QUALIFIED',
                      production_access='BLOCKED') for m in MODULES_V22 for t in m.tabs)
