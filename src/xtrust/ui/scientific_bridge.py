"""Qt adapter for fixed synthetic demonstration, not production authorization."""
from PySide6.QtCore import QObject, Slot
from xtrust.application.synthetic_preview import demo


class ScientificBridge(QObject):
    @Slot(str, result='QVariantMap')
    def preview(self, view):
        try:
            return demo(view)
        except ValueError:
            return {}
