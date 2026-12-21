from PySide6.QtCore import QObject, Property, Signal, Slot

class ProjectBridge(QObject):
    changed=Signal()
    def __init__(self, projects, parent=None):
        super().__init__(parent)
        self.service=projects
        self.current={}
        self.message='No project loaded'
        self.items=[]
        self.revisions=[]
        try:
            self.current=self.service.recover() or {}
            if self.current: self.message="Recovered last saved project"
        except Exception as exc: self.message=str(exc)
        self._refresh()
    def _refresh(self):
        try:
            self.items=self.service.list()
            self.revisions=self.service.history(self.current['project']) if self.current else []
        except Exception as exc:
            self.items=[]; self.revisions=[]; self.message=str(exc)
        self.changed.emit()
    def _run(self, action):
        try:
            item=action(); self.service.remember(item['project']); self.current=item; self.message='Project metadata saved locally'
        except Exception as exc:
            self.message=str(exc)
        self._refresh()
    @Property('QVariantList',notify=changed)
    def projects(self): return self.items
    @Property('QVariantList',notify=changed)
    def history(self): return self.revisions
    @Property(str,notify=changed)
    def name(self): return self.current.get('name','')
    @Property(str,notify=changed)
    def status(self): return self.message
    @Property(str,notify=changed)
    def mode(self): return self.current.get("mode", "Smart Guided")
    @Property(bool,notify=changed)
    def loaded(self): return bool(self.current)
    @Slot(str,str)
    def create(self,name,mode): self._run(lambda:self.service.create(name,mode))
    @Slot(str)
    def open(self,key): self._run(lambda:self.service.open(key))
    @Slot(str,str)
    def save(self,name,mode): self._run(lambda:self.service.save(self.current['project'],name,mode,self.current['revision']))
    @Slot(str)
    def restore(self,key): self._run(lambda:self.service.restore(self.current['project'],key,self.current['revision']))
    @Slot()
    def closeProject(self):
        try:
            self.service.remember(None); self.current={}; self.message='No project loaded'
        except Exception as exc: self.message=str(exc)
        self._refresh()

    @Property(str,notify=changed)
    def recommendation(self):
        return 'Open Data Hub and establish G01 data contract' if self.current else 'Create or open a project first'

    @Slot(str)
    def autosaveMode(self, mode):
        if self.current and mode != self.mode:
            self.save(self.name, mode)

    @Property('QVariantList',notify=changed)
    def workflow(self):
        from xtrust.application.project_navigation import project_navigation
        return project_navigation(self.loaded)
