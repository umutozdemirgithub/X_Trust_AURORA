from PySide6.QtCore import QObject, Property, Signal, Slot
from xtrust.navigation import GROUPS, Mode
from xtrust.application.navigation import NavigationController
from xtrust.domain.data_intelligence import catalog, qualification_summary

class ApplicationBridge(QObject):
    moduleChanged = Signal()
    modeChanged = Signal()
    rejected = Signal(str)

    def __init__(self, parent=None, state=None):
        super().__init__(parent)
        self._state = state
        self._controller = NavigationController()

    @Property("QVariantList", constant=True)
    def groups(self):
        return [{"name": name, "modules": list(modules)} for name, modules in GROUPS]

    @Property("QVariantList", constant=True)
    def dataIntelligenceCatalog(self):
        return [{**entry, 'tabs': list(entry['tabs'])} for entry in catalog()]

    @Property("QVariantMap", constant=True)
    def dataIntelligenceQualification(self):
        return qualification_summary()

    @Property("QStringList", constant=True)
    def modes(self):
        return [mode.value for mode in Mode]

    @Property(str, notify=moduleChanged)
    def activeModule(self):
        return self._controller.module

    @Property(str, notify=modeChanged)
    def mode(self):
        return self._controller.mode.value

    @Property(int, notify=modeChanged)
    def modeIndex(self):
        return self.modes.index(self.mode)

    @Slot(str, result=bool)
    def navigate(self, name):
        try:
            changed = self._controller.navigate(name)
        except ValueError:
            self.rejected.emit("Unknown module")
            return False
        if changed:
            if self._state is not None:
                self._state.update('module', self.activeModule)
            self.moduleChanged.emit()
        return True

    @Slot(str, result=bool)
    def selectMode(self, name):
        try:
            changed = self._controller.select_mode(name)
        except ValueError:
            self.rejected.emit("Unknown mode")
            return False
        if changed:
            if self._state is not None:
                self._state.update('mode', self.mode)
            self.modeChanged.emit()
        return True
