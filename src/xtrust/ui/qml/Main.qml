import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window
    width: 1200
    height: 760
    minimumWidth: 640
    minimumHeight: 480
    visible: true
    title: "X-TRUST AURORA"
    property bool dark: true
    property bool auroraEnabled: true
    readonly property color accent: dark ? "#38bdf8" : "#0369a1"
    readonly property color panelBorder: dark ? "#34465e" : "#cbd5e1"
    readonly property string activeModule: appBridge.activeModule
    readonly property var groups: appBridge.groups
    palette.window: dark ? "#101827" : "#f2f5fa"
    palette.windowText: dark ? "#e7eef9" : "#17253a"
    palette.base: dark ? "#182337" : "#ffffff"
    palette.text: dark ? "#e7eef9" : "#17253a"
    palette.button: dark ? "#22334b" : "#ffffff"
    palette.buttonText: dark ? "#e7eef9" : "#17253a"
    palette.highlight: dark ? "#245d78" : "#b6dced"
    palette.highlightedText: dark ? "#ffffff" : "#17253a"
    color: palette.window
    background: Rectangle {
        gradient: Gradient {
            GradientStop { position: 0; color: window.dark ? "#101827" : "#f2f5fa" }
            GradientStop { position: 1; color: window.auroraEnabled ? (window.dark ? "#18334a" : "#e0eff8") : window.palette.window }
        }
    }
    header: ToolBar {
        RowLayout {
            anchors.fill: parent
            anchors.margins: 8
            Label { text: "X-TRUST AURORA"; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
            ComboBox { id: mode; model: appBridge.modes; currentIndex: appBridge.modeIndex; onActivated: appBridge.selectMode(currentText); Accessible.name: "Working mode" }
            Button { text: window.auroraEnabled ? "Aurora on" : "Aurora off"; onClicked: window.auroraEnabled = !window.auroraEnabled; Accessible.name: "Toggle aurora background" }
            Button { text: window.dark ? "Light" : "Dark"; onClicked: window.dark = !window.dark; Accessible.name: "Switch theme" }
        }
    }
    RowLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 10
        ScrollView {
            Layout.preferredWidth: window.width < 900 ? 190 : 250
            Layout.fillHeight: true
            contentWidth: availableWidth
            clip: true
            ColumnLayout {
                width: parent.width
                Repeater {
                    model: window.groups
                    delegate: ColumnLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Label { text: modelData.name; font.bold: true; font.pixelSize: 11 }
                        Repeater {
                            model: modelData.modules
                            delegate: Button {
                                required property string modelData
                                text: modelData
                                Layout.fillWidth: true
                                checkable: false
                                highlighted: window.activeModule === modelData
                                background: Rectangle {
                                    radius: 6
                                    color: parent.highlighted ? window.palette.highlight : window.palette.button
                                    border.color: parent.highlighted ? window.accent : window.panelBorder
                                    border.width: parent.activeFocus ? 2 : 1
                                }
                                onClicked: appBridge.navigate(modelData)
                                Accessible.name: modelData
                            }
                        }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 12
            border.color: window.panelBorder
            color: window.palette.base
            ScrollView {
                anchors.fill: parent
                anchors.margins: 12
                contentWidth: availableWidth
                clip: true
                ColumnLayout {
                width: parent.width
                Label { text: window.activeModule; font.pixelSize: 26; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                Label { text: appBridge.mode; Layout.fillWidth: true }
                Label { text: "Module workspace — scientific engine not connected."; Layout.fillWidth: true; wrapMode: Text.Wrap }
                GroupBox {
                    title: "Background job diagnostics"
                    Layout.fillWidth: true
                    ColumnLayout {
                        anchors.fill: parent
                        Label { text: "Diagnostic task only — no scientific training"; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        Label { text: jobBridge.status }
                        Label { text: jobBridge.error; visible: text.length > 0; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        RowLayout {
                            Layout.fillWidth: true
                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 10
                                radius: 5
                                color: window.dark ? "#344155" : "#d1d9e4"
                                Rectangle {
                                    width: parent.width * jobBridge.progress / 100
                                    height: parent.height
                                    radius: 5
                                    color: window.dark ? "#38bdf8" : "#0369a1"
                                }
                            }
                            Label { text: jobBridge.progress + "%" }
                        }
                        Label { text: jobBridge.runId; elide: Text.ElideRight; Layout.fillWidth: true }
                        RowLayout {
                            Button { text: "Start diagnostic"; enabled: !jobBridge.busy; onClicked: jobBridge.start() }
                            Button { text: "Cancel"; enabled: jobBridge.busy; onClicked: jobBridge.cancel() }
                        }
                    }
                }
                GroupBox {
                    title: "Central state / recent events"
                    Layout.fillWidth: true
                    ColumnLayout {
                        anchors.fill: parent
                        Label { text: stateMonitor.summary; Layout.fillWidth: true; wrapMode: Text.Wrap }
                        Label { text: stateMonitor.history; Layout.fillWidth: true; wrapMode: Text.Wrap }
                    }
                }
                }
            }
        }
    }
    footer: ToolBar {
        RowLayout {
            anchors.fill: parent
            anchors.margins: 8
            Label { text: "Native shell | No project loaded"; Layout.fillWidth: true; elide: Text.ElideRight }
            Label { text: "CPU —  RAM —  GPU —" }
        }
    }
}
