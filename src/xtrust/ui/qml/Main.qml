import QtQuick
import QtQuick.Controls

ApplicationWindow {
    width: 1100
    height: 720
    minimumWidth: 640
    minimumHeight: 480
    visible: true
    title: "X-TRUST AURORA"
    Column {
        anchors.centerIn: parent
        spacing: 16
        Label { text: "X-TRUST AURORA"; font.pixelSize: 32 }
        Label { text: "Native foundation — S001-B01" }
        Label { text: "Scientific workflow is not connected yet." }
        Button { text: "Exit"; onClicked: Qt.quit() }
    }
}
