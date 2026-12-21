"""Qt adapter for metadata only; never supplies scientific authorization."""
from PySide6.QtCore import QObject, Property, Signal, Slot


class ProjectBridge(QObject):
    changed = Signal()
    draftChanged = Signal()
    statusChanged = Signal()

    def __init__(self, projects, parent=None):
        super().__init__(parent)
        self.service = projects
        from xtrust.infrastructure.project_checkpoint import ProjectCheckpoints
        self.checkpoints = ProjectCheckpoints(projects)
        self._checkpoint_message = ""
        self._checkpoint_path = ""
        self._checkpoint_digest = ""
        self._verified = None
        self.current = {}
        self.message = 'No project loaded'
        self.items = []
        self.revisions = []
        self._draft = None
        self._draft_error = False
        try:
            self.current = self.service.recover() or {}
            if self.current:
                self._message('Recovered last saved project')
                self._load_draft()
        except Exception as exc:
            self._message(str(exc))
        self._refresh()

    def _message(self, text):
        self.message = text
        self.statusChanged.emit()

    def _load_draft(self):
        self._draft = None
        self._draft_error = False
        if self.current:
            try:
                self._draft = self.service.draft(self.current['project'], self.current['revision'])
                if self._draft is not None:
                    self._message('Recovered unsaved name draft')
            except Exception as exc:
                self._draft_error = True
                self._message(str(exc))
        self.draftChanged.emit()

    def _refresh(self):
        try:
            self.items = self.service.list()
            self.revisions = self.service.history(self.current['project']) if self.current else []
        except Exception as exc:
            self.items = []
            self.revisions = []
            self.current = {}
            self._draft = None
            self._draft_error = False
            self._message('Project registry blocked: ' + str(exc))
        self.changed.emit()
        self.draftChanged.emit()

    def _run(self, action, message):
        try:
            item = action()
            self.service.remember(item['project'])
            self.current = item
            self._message(message)
            self._load_draft()
            self._refresh()
            return bool(self.current)
        except Exception as exc:
            self._message(str(exc))
            return False

    @Property('QVariantList', notify=changed)
    def projects(self): return self.items

    @Property('QVariantList', notify=changed)
    def history(self): return self.revisions

    @Property(str, notify=changed)
    def name(self): return self.current.get('name', '')

    @Property(str, notify=draftChanged)
    def editName(self): return self._draft if self._draft is not None else self.name

    @Property(bool, notify=draftChanged)
    def hasDraft(self): return self._draft is not None or self._draft_error

    @Property(bool, notify=draftChanged)
    def draftBlocked(self): return self._draft_error

    @Property(str, notify=statusChanged)
    def status(self): return self.message

    @Property(str, notify=changed)
    def mode(self): return self.current.get('mode', 'Smart Guided')

    @Property(bool, notify=changed)
    def loaded(self): return bool(self.current)

    @Property(str, notify=changed)
    def revision(self): return self.current.get('revision', '')

    @Slot(str, str, result=bool)
    def create(self, name, mode):
        return self._run(lambda: self.service.create(name, mode), 'Project created locally')

    @Slot(str, result=bool)
    def open(self, key):
        return self._run(lambda: self.service.open(key), 'Project opened')

    @Slot(str, str, result=bool)
    def save(self, name, mode):
        if not self.current or self._draft_error:
            return False
        return self._run(lambda: self.service.save(self.current['project'], name, mode, self.current['revision']), 'Project metadata saved locally')

    @Slot(str, result=bool)
    def restore(self, key):
        if not self.current:
            return False
        return self._run(lambda: self.service.restore(self.current['project'], key, self.current['revision']), 'Revision restored as a new revision')

    @Slot(str)
    def edit(self, name):
        if not self.current or self._draft_error:
            return
        try:
            self.service.save_draft(self.current['project'], name, self.current['revision'])
            self._draft = name if name != self.name else None
            self._message('Draft saved locally · commit with Save' if self._draft is not None else 'No unsaved draft')
            self.draftChanged.emit()
        except Exception as exc:
            self._message('Draft not saved: ' + str(exc))

    @Slot(result=bool)
    def discardDraft(self):
        if not self.current:
            return False
        try:
            self.service.discard_draft(self.current['project'], self.current['revision'])
            self._message('Draft discarded')
            self._load_draft()
            return True
        except Exception as exc:
            self._message(str(exc))
            return False

    @Slot()
    def closeProject(self):
        try:
            self.service.remember(None)
            self.current = {}
            self._draft = None
            self._draft_error = False
            self._message('Project closed; persisted drafts retained')
        except Exception as exc:
            self._message(str(exc))
        self._refresh()

    @Property(str, notify=changed)
    def recommendation(self):
        if not self.current:
            return 'Create or open a project first'
        return {
            'Automatic': 'Automatic execution unavailable; establish G01 data contract first',
            'Smart Guided': 'Next step: open Data Hub and establish G01 data contract',
            'Expert': 'Inspect Data Hub requirements; scientific execution remains locked',
        }[self.mode]

    @Slot(str, result=bool)
    def autosaveMode(self, mode):
        if not self.current or mode == self.mode:
            return True
        return self._run(lambda: self.service.save_mode(self.current['project'], mode, self.current['revision']), 'Working mode saved')

    @Property('QVariantList', notify=changed)
    def workflow(self):
        from xtrust.application.project_navigation import project_navigation
        return project_navigation(self.loaded)

    checkpointChanged = Signal()

    @Property(str, notify=checkpointChanged)
    def checkpointStatus(self): return self._checkpoint_message

    @Property(str, notify=checkpointChanged)
    def checkpointPath(self): return self._checkpoint_path

    @Property(str, notify=checkpointChanged)
    def checkpointDigest(self): return self._checkpoint_digest

    @Property(int, notify=checkpointChanged)
    def pendingCheckpoints(self):
        return self.checkpoints.pending_count()

    @Slot(result=bool)
    def exportCheckpoint(self):
        if not self.current:
            return False
        try:
            from pathlib import Path
            path, sha = self.checkpoints.export(self.current["project"], self.current["revision"],
                                                Path(self.service.store.path).parent / "checkpoints")
            self._checkpoint_path, self._checkpoint_digest = str(path), sha
            self._checkpoint_message = "Metadata checkpoint exported. Keep the SHA-256 separately."
            self.checkpointChanged.emit()
            return True
        except Exception:
            self._checkpoint_message = "Export blocked: integrity, storage or revision conflict."
            self.checkpointChanged.emit()
            return False

    @Slot(str, str, result=bool)
    def dryRunCheckpoint(self, path, sha):
        self._verified = None
        try:
            result = self.checkpoints.dry_run(path, sha)
            self._verified = (path, sha)
            self._checkpoint_message = f"Dry-run passed: {result['revisions']} revisions. Metadata only."
            ok = True
        except Exception:
            self._checkpoint_message = "Dry-run blocked: hash, schema, existing project or file error."
            ok = False
        self.checkpointChanged.emit()
        return ok

    @Slot(str, str, result=bool)
    def restoreCheckpoint(self, path, sha):
        if self._verified != (path, sha):
            self._checkpoint_message = "Run dry-run for this file and SHA first."
            self.checkpointChanged.emit()
            return False
        self._verified = None
        try:
            self.checkpoints.restore(path, sha)
            self._refresh()
            self._checkpoint_message = "Metadata restored as a separate project. Scientific gates remain NOT RUN."
            ok = True
        except Exception:
            self._checkpoint_message = "Restore blocked; existing projects unchanged."
            ok = False
        self.checkpointChanged.emit()
        return ok
