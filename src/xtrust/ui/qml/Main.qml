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
    property string activeModule: "Overview"
    property var groups: [
        {name:"OVERVIEW", modules:["Overview"]},
        {name:"DATA", modules:["Data Hub","Data Analysis","Preprocessing"]},
        {name:"MODELLING", modules:["Model Selection","Hyperparameter Optimization","AutoML","Training Studio","Model Arena"]},
        {name:"TRUST & RESEARCH", modules:["Explainable AI","Robustness Lab","Fairness Lab","Uncertainty Lab"]},
        {name:"EXPERIMENTS", modules:["Experiments","Reports"]},
        {name:"SYSTEM", modules:["Settings & Diagnostics"]}
    ]
    palette.window: dark ? "#101827" : "#f2f5fa"
    palette.windowText: dark ? "#e7eef9" : "#17253a"
    palette.base: dark ? "#182337" : "#ffffff"
    palette.text: dark ? "#e7eef9" : "#17253a"
    palette.button: dark ? "#22334b" : "#ffffff"
    palette.buttonText: dark ? "#e7eef9" : "#17253a"
    palette.highlight: dark ? "#245d78" : "#b6dced"
    palette.highlightedText: dark ? "#ffffff" : "#17253a"
    color: palette.window
    header: ToolBar {
        RowLayout {
            anchors.fill: parent
            anchors.margins: 8
            Label { text: "X-TRUST AURORA"; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
            ComboBox { id: mode; model: ["Automatic","Smart Guided","Expert"]; currentIndex: 1; Accessible.name: "Working mode" }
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
                                checkable: true
                                checked: window.activeModule === modelData
                                onClicked: window.activeModule = modelData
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
            radius: 8
            color: window.palette.base
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 20
                Label { text: window.activeModule; font.pixelSize: 26; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                Label { text: mode.currentText; Layout.fillWidth: true }
                Label { text: "Module workspace — scientific engine not connected."; Layout.fillWidth: true; wrapMode: Text.Wrap }
                Item { Layout.fillHeight: true }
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
