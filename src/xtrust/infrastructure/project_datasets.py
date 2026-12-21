"""Project-scoped dataset metadata association; internal synthetic qualification only."""
from contextlib import closing
from xtrust.infrastructure.dataset_registry import DatasetRegistry
from xtrust.application.execution_policy import ExecutionPolicy, Operation


class ProjectDatasets:
    def __init__(self, projects):
        self.projects = projects
        self.store = projects.store
        self.registry = DatasetRegistry(self.store)
        with closing(self.store.connect()) as db, db:
            db.execute('''CREATE TABLE IF NOT EXISTS project_datasets(
                project TEXT NOT NULL REFERENCES projects(id),
                revision TEXT NOT NULL REFERENCES artifacts(id),
                dataset TEXT NOT NULL REFERENCES artifacts(id),
                PRIMARY KEY(project,revision,dataset))''')

    def attach(self, project, revision, dataset):
        ExecutionPolicy().authorize(Operation.SCIENTIFIC)
        return self._attach(project, revision, dataset)

    def _attach(self, project, revision, dataset):
        """Internal primitive, not a security boundary; use only trusted fixtures."""
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            self.projects._expect(db, project, revision)
            self.registry.read(dataset)
            db.execute('INSERT OR IGNORE INTO project_datasets VALUES (?,?,?)',
                       (project, revision, dataset))

    def list_keys(self, project, revision):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN')
            self.projects._expect(db, project, revision)
            return tuple(r[0] for r in db.execute(
                'SELECT dataset FROM project_datasets WHERE project=? AND revision=? ORDER BY dataset',
                (project, revision)))
