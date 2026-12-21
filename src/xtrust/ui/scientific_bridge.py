"""Qt adapter for fixed synthetic demonstration, not production authorization."""
from PySide6.QtCore import QObject, Slot
from xtrust.application.synthetic_preview import demo, advisor_preview, overview_preview


class ScientificBridge(QObject):
    @Slot(str, result='QVariantMap')
    def preview(self, view):
        try:
            return demo(view)
        except ValueError:
            return {}

    @Slot(str, result='QVariantMap')
    def advisor(self, view):
        try:
            return advisor_preview(view)
        except ValueError:
            return {}

    @Slot(result='QVariantMap')
    def overview(self):
        return overview_preview()
