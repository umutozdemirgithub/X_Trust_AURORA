import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: window
    width: 1380
    height: 820
    minimumWidth: 640
    minimumHeight: 480
    visible: true
    title: "X-TRUST AURORA · Research Cockpit"
    property bool dark: true
    property bool auroraEnabled: true
    property bool reducedMotion: false
    property bool advisorEnabled: true
    property bool compact: width < 1050
    property bool mobileLayout: width < 780
    property bool sidebarExpanded: !mobileLayout
    readonly property color bg: dark ? "#0A1020" : "#F3F7FC"
    readonly property color surface: dark ? "#121F35" : "#FFFFFF"
    readonly property color raised: dark ? "#1A2B45" : "#EAF1FA"
    readonly property color textMain: dark ? "#F2F6FD" : "#14263E"
    readonly property color textMuted: dark ? "#B8C9DB" : "#455D76"
    readonly property color accent: dark ? "#62DBF4" : "#076E95"
    readonly property color purple: dark ? "#BB9EFF" : "#6948AA"
    readonly property color panelBorder: dark ? "#3F5671" : "#B3C5D8"
    readonly property color positive: dark ? "#7EE6C3" : "#147A5A"
    readonly property string activeModule: appBridge.activeModule
    readonly property var groups: appBridge.groups
    readonly property bool motionActive: auroraEnabled && !reducedMotion && visible
    palette.window: dark ? "#0A1020" : "#F3F7FC"
    palette.windowText: dark ? "#F2F6FD" : "#14263E"
    palette.base: dark ? "#121F35" : "#FFFFFF"
    palette.text: dark ? "#F2F6FD" : "#14263E"
    palette.button: dark ? "#1A2B45" : "#EAF1FA"
    palette.buttonText: dark ? "#F2F6FD" : "#14263E"
    palette.highlight: dark ? "#245D78" : "#B6DCED"
    palette.highlightedText: dark ? "#FFFFFF" : "#14263E"
    color: bg

    background: Item {
        Rectangle { anchors.fill: parent; color: window.bg }
        Rectangle {
            id: auroraWave
            visible: window.auroraEnabled
            x: -width * 0.28
            y: -height * 0.35
            width: parent.width * 1.32
            height: parent.height * 1.15
            opacity: window.dark ? 0.30 : 0.58
            gradient: Gradient {
                GradientStop { position: 0; color: window.dark ? "#19486E" : "#D8EDFC" }
                GradientStop { position: 0.5; color: window.dark ? "#20234A" : "#EFE9FF" }
                GradientStop { position: 1; color: window.bg }
            }
            SequentialAnimation on rotation {
                running: window.motionActive
                loops: Animation.Infinite
                NumberAnimation { from: -4; to: 4; duration: 14000; easing.type: Easing.InOutSine }
                NumberAnimation { from: 4; to: -4; duration: 14000; easing.type: Easing.InOutSine }
            }
        }
    }

    component SurfaceCard: Rectangle {
        property string heading: ""
        property string detail: ""
        radius: 14
        color: window.surface
        border.color: window.panelBorder
        border.width: 1
    }

    header: ToolBar {
        height: 64
        background: Rectangle { color: window.surface; border.color: window.panelBorder }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16; anchors.rightMargin: 16
            spacing: 10
            Button {
                text: window.sidebarExpanded ? "☰" : "☷"
                onClicked: window.sidebarExpanded = !window.sidebarExpanded
                Accessible.name: "Toggle navigation"
                ToolTip.visible: hovered; ToolTip.text: "Show or hide navigation"
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Label { text: "X-TRUST  /  AURORA"; font.bold: true; font.pixelSize: 17; color: window.accent; elide: Text.ElideRight; Layout.fillWidth: true }
                Label { text: window.compact ? "SCIENTIFIC WORKSPACE" : "ADVANCED SCIENTIFIC RESEARCH WORKSPACE"; color: window.textMuted; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
            }
            ComboBox {
                id: mode
                model: appBridge.modes
                currentIndex: appBridge.modeIndex
                implicitWidth: window.mobileLayout ? 126 : 160
                onActivated: appBridge.selectMode(currentText)
                Accessible.name: "Working mode"
            }
            Button {
                text: window.auroraEnabled ? "Aurora ON" : "Aurora OFF"
                onClicked: window.auroraEnabled = !window.auroraEnabled
                Accessible.name: "Toggle aurora background"
                ToolTip.visible: hovered; ToolTip.text: "Control the decorative Aurora layer"
            }
            Button {
                text: window.dark ? "Light" : "Dark"
                onClicked: window.dark = !window.dark
                Accessible.name: "Switch theme"
            }
            Button {
                text: window.reducedMotion ? "Motion off" : "Motion on"
                visible: !window.compact
                onClicked: window.reducedMotion = !window.reducedMotion
                Accessible.name: "Reduce motion"
            }
            Button {
                text: "⛶"
                onClicked: window.visibility = window.visibility === Window.FullScreen ? Window.Windowed : Window.FullScreen
                Accessible.name: "Toggle fullscreen"
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: window.compact ? 8 : 14
        spacing: 12
        Rectangle {
            id: sidebar
            visible: window.sidebarExpanded
            Layout.preferredWidth: window.compact ? 208 : 254
            Layout.minimumWidth: 180
            Layout.fillHeight: true
            radius: 14
            color: window.surface
            border.color: window.panelBorder
            ScrollView {
                anchors.fill: parent
                anchors.margins: 12
                contentWidth: availableWidth
                clip: true
                ColumnLayout {
                    width: parent.width
                    spacing: 9
                    Label { text: "RESEARCH MODULES"; color: window.textMuted; font.bold: true; font.pixelSize: 10; Layout.bottomMargin: 5 }
                    Repeater {
                        model: window.groups
                        delegate: ColumnLayout {
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 4
                            Label { text: modelData.name; color: window.accent; font.bold: true; font.pixelSize: 10; Layout.topMargin: 12 }
                            Repeater {
                                model: modelData.modules
                                delegate: Button {
                                    required property string modelData
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 35
                                    text: modelData
                                    font.pixelSize: 12
                                    highlighted: window.activeModule === modelData
                                    onClicked: appBridge.navigate(modelData)
                                    Accessible.name: modelData
                                    ToolTip.visible: hovered
                                    ToolTip.text: modelData
                                    background: Rectangle {
                                        radius: 8
                                        color: parent.highlighted ? window.palette.highlight : (parent.hovered ? window.raised : window.surface)
                                        border.color: parent.activeFocus ? window.accent : (parent.highlighted ? window.accent : "transparent")
                                        border.width: parent.activeFocus ? 2 : 1
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 16
            color: window.surface
            border.color: window.panelBorder
            ScrollView {
                anchors.fill: parent
                anchors.margins: window.compact ? 12 : 20
                contentWidth: availableWidth
                clip: true
                ColumnLayout {
                    width: parent.width
                    spacing: 14
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            Label { text: window.activeModule; font.bold: true; font.pixelSize: window.compact ? 22 : 28; color: window.textMain; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            Label { text: "Research workspace  /  " + appBridge.mode; color: window.textMuted; font.pixelSize: 12 }
                        }
                        Label { text: "NATIVE DESKTOP"; color: window.positive; font.bold: true; font.pixelSize: 10; visible: !window.mobileLayout }
                    }
                    Label { text: "Module workspace — scientific engine not connected."; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    GridLayout {
                        id: kpiGrid
                        visible: window.activeModule === "Overview"
                        Layout.fillWidth: true
                        columns: width < 720 ? 2 : 4
                        columnSpacing: 10; rowSpacing: 10
                        Repeater {
                            model: dashboardBridge.scientificKpis
                            delegate: SurfaceCard {
                                required property var modelData
                                Layout.fillWidth: true
                                Layout.minimumWidth: 116
                                Layout.preferredHeight: 102
                                color: window.raised
                                ColumnLayout {
                                    anchors.fill: parent; anchors.margins: 12
                                    Label { text: modelData.name; color: window.textMuted; font.pixelSize: 11 }
                                    Label { text: modelData.value; color: window.textMain; font.bold: true; font.pixelSize: 26 }
                                    Label { text: modelData.detail; color: window.textMuted; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true }
                                }
                            }
                        }
                    }
                    SurfaceCard {
                        visible: window.activeModule === "Overview"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 220
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 15; spacing: 10
                            Label { text: "SCIENTIFIC GATES  ·  G01–G07"; color: window.accent; font.bold: true; font.pixelSize: 12 }
                            Repeater {
                                model: dashboardBridge.gates
                                delegate: RowLayout {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    Label { text: modelData.name; color: window.textMain; Layout.fillWidth: true; font.pixelSize: 12 }
                                    Label { text: modelData.status; color: window.textMuted; font.pixelSize: 11 }
                                }
                            }
                        }
                    }
                    ColumnLayout {
                        visible: window.activeModule === "Overview"
                        Layout.fillWidth: true
                        spacing: 8
                        Label { text: "RESEARCH VISUALIZATIONS"; color: window.accent; font.bold: true; font.pixelSize: 12 }
                        Label { text: "No verified run metrics · visualizations do not invent data."; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            ScientificPlot {
                                Layout.fillWidth: true; Layout.preferredHeight: 184
                                ink: window.textMain; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                            }
                            ScientificDonut {
                                visible: !window.mobileLayout
                                Layout.fillWidth: true; Layout.preferredHeight: 184
                                ink: window.textMain; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                            }
                        }
                        ScientificDataTable {
                            Layout.fillWidth: true; Layout.preferredHeight: 180
                            ink: window.textMain; muted: window.textMuted; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                        }
                    }
                    SurfaceCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 171
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 14
                            Label { text: "BACKGROUND JOB DIAGNOSTICS"; color: window.accent; font.bold: true; font.pixelSize: 12 }
                            Label { text: "Diagnostic task only — no scientific training"; color: window.textMuted; font.pixelSize: 11 }
                            RowLayout {
                                Layout.fillWidth: true
                                Label { text: jobBridge.status; color: window.textMain; Layout.preferredWidth: 90 }
                                ProgressBar { Layout.fillWidth: true; from: 0; to: 100; value: jobBridge.progress; Accessible.name: "Diagnostic progress" }
                                Label { text: jobBridge.progress + "%"; color: window.textMain }
                            }
                            Label { text: jobBridge.error; visible: text.length > 0; color: window.dark ? "#FF9CAA" : "#AD2E47"; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            RowLayout {
                                Layout.fillWidth: true
                                Button { text: "Start diagnostic"; enabled: !jobBridge.busy; onClicked: jobBridge.start(); Accessible.name: "Start diagnostic" }
                                Button { text: "Cancel"; enabled: jobBridge.busy; onClicked: jobBridge.cancel(); Accessible.name: "Cancel diagnostic" }
                                Label { text: jobBridge.runId; Layout.fillWidth: true; elide: Text.ElideRight; color: window.textMuted; font.pixelSize: 10 }
                            }
                        }
                    }
                    SurfaceCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 130
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 14
                            Label { text: "CENTRAL STATE / RECENT EVENTS"; color: window.accent; font.bold: true; font.pixelSize: 12 }
                            Label { text: stateMonitor.summary; Layout.fillWidth: true; color: window.textMain; wrapMode: Text.Wrap; font.pixelSize: 11 }
                            Label { text: stateMonitor.history; Layout.fillWidth: true; color: window.textMuted; wrapMode: Text.Wrap; font.pixelSize: 10 }
                        }
                    }
                }
            }
        }
        Rectangle {
            visible: window.advisorEnabled && !window.compact
            Layout.preferredWidth: 208
            Layout.fillHeight: true
            radius: 14; color: window.surface; border.color: window.panelBorder
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 14
                Label { text: "SMART ADVISOR"; color: window.accent; font.bold: true; font.pixelSize: 12 }
                Label { text: "Scientific guidance is unavailable until a verified project and prerequisite gates are connected."; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                Item { Layout.fillHeight: true }
                Button { text: "Hide advisor"; onClicked: window.advisorEnabled = false; Layout.fillWidth: true }
            }
        }
    }
    footer: ToolBar {
        height: 40
        background: Rectangle { color: window.surface; border.color: window.panelBorder }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14
            Label { text: "No project loaded  ·  Scientific results: NOT RUN"; Layout.fillWidth: true; elide: Text.ElideRight; color: window.textMuted; font.pixelSize: 11 }
            Button { text: "Advisor"; visible: !window.compact && !window.advisorEnabled; onClicked: window.advisorEnabled = true }
            Label { text: "CPU " + resourceTelemetry.cpu + "   RAM " + resourceTelemetry.ram + "   GPU " + resourceTelemetry.gpu; color: window.textMain; font.pixelSize: 11; Accessible.name: "Live system resource monitor" }
        }
    }
    Shortcut { sequence: "Ctrl+1"; onActivated: window.dark = !window.dark }
    Shortcut { sequence: "Ctrl+2"; onActivated: window.auroraEnabled = !window.auroraEnabled }
    Shortcut { sequence: "Ctrl+M"; onActivated: window.reducedMotion = !window.reducedMotion }
    Shortcut { sequence: "Escape"; onActivated: { if (window.visibility === Window.FullScreen) window.visibility = Window.Windowed } }
}
