"""Read-only project prerequisites; never grants scientific authorization."""
from xtrust.domain.gates import Gate

MODULES = ('Data Hub', 'Preprocessing', 'Model Selection', 'Model Arena', 'Training Studio', 'Training Studio', 'Reports')

def project_navigation(project_loaded: bool):
    return [{'gate': int(g), 'module': MODULES[int(g)-1],
             'status': 'NOT RUN',
             'detail': ('Data contract required; engine not connected' if project_loaded else 'Create or open a project') if int(g)==1 else 'Previous scientific gate required',
             'navigable': project_loaded and int(g)==1} for g in Gate]
