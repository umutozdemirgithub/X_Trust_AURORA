import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import QtCore
import QtQuick.Dialogs

ApplicationWindow {
    id: window
    font.family: "Segoe UI"
    font.pixelSize: 13
    width: 1380
    height: 820
    minimumWidth: 640
    minimumHeight: 480
    visible: true
    title: "X-TRUST AURORA · Research Cockpit"
    Settings {
        category: "AuroraAppearance"
        property alias dark: window.dark
        
        property alias advisorEnabled: window.advisorEnabled
    }
    property string activeVault: ""
    property var activeColumns: []
    property var activeAnalysisColumns: []
    property var activeAudit: ({})
    property var activeSchema: []
    property var sealedVaultList: []
    function clearActiveDataset() {
        activeVault = ""; activeColumns = []; activeAnalysisColumns = []; activeAudit = ({}); activeSchema=[]
    }
    function activateVault(vault) {
        clearActiveDataset()
        var result = scientificBridge.preprocessingAudit(vault)
        if (result.status !== "READY") return false
        activeAudit = result
        activeColumns = result.features.map(function(f){return f.name})
        var roles = scientificBridge.workbenchExecute("Strict Schema Definition","sealed_schema",JSON.stringify({vault:vault}))
        if (roles.status !== "COMPLETED") { clearActiveDataset(); return false }
        activeSchema=roles.result.columns
        activeAnalysisColumns = activeSchema.map(function(c){return c.name})
        activeVault = vault
        return true
    }
    function refreshDatasets() {
        sealedVaultList = scientificBridge.trustedLocal && projectBridge.loaded ? scientificBridge.sealedVaults() : []
    }
    Connections {
        target: projectBridge
        function onChanged() {
            window.clearActiveDataset(); guided.resetStage(); window.refreshDatasets()
        }
    }
    Connections {
        target: scientificBridge
        function onProfileChanged() {
            window.clearActiveDataset(); guided.resetStage(); window.refreshDatasets()
        }
    }
    Component.onCompleted: if (typeof scientificBridge !== "undefined") refreshDatasets()
    onActiveModuleChanged: if (workspaceScroll.contentItem) workspaceScroll.contentItem.contentY = 0
    property string moduleQuery: ""
    property bool dark: true
    readonly property bool reducedMotion: false
    property bool advisorEnabled: true
    property bool compact: width < 1050
    property bool mobileLayout: width < 780
    property bool sidebarExpanded: !mobileLayout
    readonly property color bg: dark ? "#080D21" : "#E9E9FA"
    readonly property color surface: dark ? "#121D36" : "#F5F5FF"
    readonly property color raised: dark ? "#1B3049" : "#E5EEF9"
    readonly property color textMain: dark ? "#F2F6FD" : "#14263E"
    readonly property color textMuted: dark ? "#B8C9DB" : "#455D76"
    readonly property color accent: dark ? "#62DBF4" : "#076E95"
    readonly property color purple: dark ? "#BB9EFF" : "#6948AA"
    readonly property color panelBorder: dark ? "#30465E" : "#C5D5E5"
    readonly property color positive: dark ? "#7EE6C3" : "#147A5A"
    readonly property string activeModule: appBridge.activeModule
    readonly property var groups: appBridge.groups
    readonly property bool motionActive: !reducedMotion && visible
    palette.window: dark ? "#080D21" : "#E9E9FA"
    palette.windowText: dark ? "#F2F6FD" : "#14263E"
    palette.base: dark ? "#121D36" : "#F5F5FF"
    palette.text: dark ? "#F2F6FD" : "#14263E"
    palette.button: dark ? "#1B3049" : "#E5EEF9"
    palette.buttonText: dark ? "#F2F6FD" : "#14263E"
    palette.highlight: dark ? "#164B60" : "#CDE9F4"
    palette.highlightedText: dark ? "#FFFFFF" : "#14263E"
    color: bg

    readonly property var hues: dark ? ["#58E5F5", "#B6A0FF", "#70E8B9", "#FFD18B", "#F5A3DC", "#8BB9FF"] : ["#086B85", "#6542A5", "#08765A", "#875000", "#A13778", "#285DA9"]
    function moduleHue(name) {
        var names = ["Overview", "Data Hub", "Data Analysis", "Preprocessing", "Model Selection", "Hyperparameter Optimization", "AutoML", "Training Studio", "Model Arena", "Explainable AI", "Robustness Lab", "Fairness Lab", "Uncertainty Lab"]
        var i = names.indexOf(name)
        return hues[(i < 0 ? 5 : i) % hues.length]
    }
    background: Item {
        Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: window.dark ? "#132C49" : "#CBEFF8" } GradientStop { position: 0.5; color: window.dark ? "#34234D" : "#EAD9FA" } GradientStop { position: 1; color: window.dark ? "#12453F" : "#D2F5E5" } } }
        Canvas {
            id: auroraWave
            anchors.fill: parent
            property real phase: 0
            onPhaseChanged: requestPaint()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                var c = getContext("2d"); c.clearRect(0,0,width,height)
                var colors = ["#43DDF0", "#A67CF5", "#EF91D0", "#59DDB0"]
                for (var i=0; i<4; ++i) {
                    c.beginPath(); c.moveTo(-30,height*(0.18+i*0.20))
                    c.bezierCurveTo(width*0.25,height*(0.02+i*0.19)+phase*35,width*0.65,height*(0.48+i*0.13)-phase*35,width+30,height*(0.12+i*0.23))
                    c.strokeStyle=colors[i]; c.globalAlpha=0.065; c.lineWidth=150; c.stroke()
                    c.globalAlpha=0.10; c.lineWidth=100; c.stroke()
                    c.globalAlpha=0.12; c.lineWidth=48; c.stroke()
                    c.globalAlpha=0.12; c.lineWidth=9; c.stroke()
                }
                c.globalAlpha=1
            }
            Timer { interval: 100; repeat: true; running: window.motionActive; onTriggered: auroraWave.phase = Math.sin(Date.now()/6500) }
        }
    }

    component ModuleGlyph: Canvas {
        property int glyph: 0
        property color ink: window.accent
        onGlyphChanged: requestPaint()
        onInkChanged: requestPaint()
        onPaint: {
            var c=getContext("2d"); c.clearRect(0,0,width,height); c.save(); c.scale(width/24,height/24)
            c.strokeStyle=ink; c.lineWidth=1.7; c.lineCap="round"; c.lineJoin="round"
            var paths=[[[3,12],[12,4],[21,12],[21,21],[3,21],[3,12]],[[4,5],[20,5],[20,19],[4,19],[4,5],[20,5]],[[3,20],[3,4],[3,20],[21,20]],[[3,5],[21,5],[14,13],[14,20],[10,18],[10,13],[3,5]],[[12,3],[21,12],[12,21],[3,12],[12,3]],[[3,6],[21,6],[21,12],[3,12],[3,18],[21,18]],[[12,2],[15,9],[22,12],[15,15],[12,22],[9,15],[2,12],[9,9],[12,2]],[[6,3],[20,12],[6,21],[6,3]],[[3,20],[3,12],[8,12],[8,20],[12,20],[12,4],[17,4],[17,20],[21,20]],[[2,12],[7,6],[17,6],[22,12],[17,18],[7,18],[2,12]],[[12,3],[21,7],[19,16],[12,22],[5,16],[3,7],[12,3]],[[12,3],[12,21],[5,21],[19,21],[12,21],[12,7],[3,7],[21,7]],[[2,14],[6,8],[10,16],[14,6],[18,14],[22,10]],[[9,3],[15,3],[15,10],[21,20],[3,20],[9,10],[9,3]],[[5,3],[15,3],[20,8],[20,21],[5,21],[5,3]],[[3,6],[21,6],[3,12],[21,12],[3,18],[21,18]]]
            var p=paths[glyph%paths.length]; c.beginPath(); c.moveTo(p[0][0],p[0][1]); for(var j=1;j<p.length;j++) c.lineTo(p[j][0],p[j][1]); c.stroke(); c.restore()
        }
    }
    component LiveTrace: Canvas {
        property var samples: []
        property color ink: window.accent
        onSamplesChanged: requestPaint()
        onInkChanged: requestPaint()
        onPaint: {
            var c=getContext("2d"); c.clearRect(0,0,width,height)
            if(samples.length < 2) return
            c.strokeStyle=ink; c.lineWidth=1.5; c.beginPath()
            for(var i=0;i<samples.length;i++) { var x=i*(width-2)/(samples.length-1)+1; var y=height-2-Math.max(0,Math.min(100,samples[i]))*(height-4)/100; if(i===0)c.moveTo(x,y);else c.lineTo(x,y) }
            c.stroke()
        }
    }
    component AuroraMark: Item {
        implicitWidth: 34; implicitHeight: 34
        Rectangle { anchors.fill: parent; radius: 10; color: window.raised; border.color: window.purple }
        Canvas {
            anchors.fill: parent; onPaint: {
                var c=getContext("2d"); c.clearRect(0,0,width,height)
                var g=c.createLinearGradient(0,height,width,0); g.addColorStop(0,"#62EBD1"); g.addColorStop(0.5,"#57CFFF"); g.addColorStop(1,"#B68AFF")
                c.strokeStyle=g; c.lineCap="round"; c.lineWidth=3
                for(var i=0;i<3;i++){ c.beginPath(); c.moveTo(6,24-i*4); c.bezierCurveTo(13,28-i*4,18,5+i*3,28,10+i*3); c.stroke() }
            }
        }
    }
    component PremiumButton: Button {
        id: control
        implicitWidth: Math.max(36, label.implicitWidth + 24)
        implicitHeight: 36
        font.pixelSize: 12
        contentItem: Text {
            id: label
            text: control.text; font: control.font
            color: control.enabled ? window.textMain : window.textMuted
            opacity: control.enabled ? 1 : 0.65
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            radius: 9
            gradient: Gradient { GradientStop { position: 0; color: control.down || control.hovered || control.highlighted ? window.palette.highlight : window.raised } GradientStop { position: 1; color: window.surface } }
            border.color: control.activeFocus || control.hovered || control.highlighted ? window.accent : window.panelBorder
            border.width: control.activeFocus ? 2 : 1
        }
    }
    component ProjectCombo: ComboBox {
        id: pc
        implicitHeight: 36
        implicitWidth: 180
        background: Rectangle { radius: 8; color: window.raised; border.color: pc.activeFocus ? window.accent : window.panelBorder }
        contentItem: Text { text: pc.displayText; color: window.textMain; verticalAlignment: Text.AlignVCenter; leftPadding: 10; rightPadding: 25; elide: Text.ElideRight }
        indicator: Text { x: pc.width - 22; y: (pc.height-height)/2; text: "⌄"; color: window.accent }
        delegate: ItemDelegate {
            required property int index
            required property var modelData
            width: pc.width; height: 34
            contentItem: Text { text: pc.textRole ? modelData[pc.textRole] : modelData; color: window.textMain; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
            background: Rectangle { color: parent.hovered || pc.highlightedIndex === index ? window.raised : window.surface; radius: 5 }
        }
        popup: Popup { y: pc.height + 3; width: pc.width; implicitHeight: Math.min(240, contentItem.implicitHeight + 8); padding: 4; contentItem: ListView { clip: true; implicitHeight: contentHeight; model: pc.popup.visible ? pc.delegateModel : null; currentIndex: pc.highlightedIndex } background: Rectangle { color: window.surface; border.color: window.accent; radius: 8 } }
    }
    component SurfaceCard: Rectangle {
        property string heading: ""
        property string detail: ""
        radius: 14
        gradient: Gradient { GradientStop { position: 0; color: Qt.tint(window.surface, window.dark ? "#223B6190" : "#22C5B4F4") } GradientStop { position: 1; color: window.surface } }
        border.color: window.panelBorder
        border.width: 1
    }

    header: ToolBar {
        height: 62
        background: Rectangle { color: window.dark ? "#E6121D36" : "#F0F4F1FF"; border.color: window.panelBorder }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16; anchors.rightMargin: 16
            spacing: 7
            PremiumButton {
                text: window.sidebarExpanded ? "☰" : "☷"
                onClicked: window.sidebarExpanded = !window.sidebarExpanded
                Accessible.name: "Toggle navigation"
                ToolTip.visible: hovered; ToolTip.text: "Show or hide navigation"
            }
            AuroraMark { Layout.preferredWidth: 34; Layout.preferredHeight: 34 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Label { text: "X-TRUST  /  AURORA"; font.bold: true; font.pixelSize: 17; color: window.accent; elide: Text.ElideRight; Layout.fillWidth: true }
                Label { text: window.compact ? "SCIENTIFIC WORKSPACE" : "ADVANCED SCIENTIFIC RESEARCH WORKSPACE"; color: window.textMuted; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
            }
            TextField {
                id: moduleSearch
                visible: !window.compact
                Layout.preferredWidth: 172
                placeholderText: "Search modules…"
                color: window.textMain; placeholderTextColor: window.textMuted
                onTextChanged: window.moduleQuery = text
                background: Rectangle { radius: 9; color: window.raised; border.color: moduleSearch.activeFocus ? window.accent : window.panelBorder }
            }
            ComboBox {
                id: mode
                enabled: !analysisPoll.running && !actionLayout.batchRun.running && !prep.cvJob
                objectName:"workingModePicker"
                model: appBridge.modes
                currentIndex: appBridge.modeIndex
                implicitWidth: window.mobileLayout ? 112 : 146
                implicitHeight: 36
                background: Rectangle { radius: 9; color: window.raised; border.color: mode.activeFocus ? window.accent : window.panelBorder }
                contentItem: Text { text: mode.displayText; color: window.textMain; verticalAlignment: Text.AlignVCenter; leftPadding: 10; rightPadding: 25; font.pixelSize: 12 }
                indicator: Text { x: mode.width - 22; y: (mode.height-height)/2; text: "⌄"; color: window.accent; font.pixelSize: 18 }
                delegate: ItemDelegate {
                    required property int index
                    required property string modelData
                    width: mode.width; height: 34
                    text: modelData
                    contentItem: Text { text: modelData; color: window.textMain; verticalAlignment: Text.AlignVCenter; leftPadding: 8 }
                    background: Rectangle { color: parent.hovered || mode.highlightedIndex === index ? window.palette.highlight : window.surface; radius: 5 }
                }
                popup: Popup { y: mode.height + 3; width: mode.width; implicitHeight: contentItem.implicitHeight + 8; padding: 4; contentItem: ListView { clip: true; implicitHeight: contentHeight; model: mode.popup.visible ? mode.delegateModel : null; currentIndex: mode.highlightedIndex } background: Rectangle { color: window.surface; border.color: window.accent; radius: 8 } }
                onActivated: {
                    // View-mode changes must not fork the revision holding scientific receipts.
                    if(projectBridge.loaded && (window.activeVault!=="" || window.sealedVaultList.length>0 || !scientificBridge.trustedLocal)) {
                        appBridge.selectMode(currentText)
                    } else if(projectBridge.autosaveMode(currentText)) {
                        appBridge.selectMode(currentText); if(projectBridge.loaded) projectName.text=projectBridge.editName
                    }
                    currentIndex=Qt.binding(function(){return appBridge.modeIndex})
                }
                ToolTip.visible: hovered
                ToolTip.text: "View mode. Existing sealed research stays bound to its original revision."
                Accessible.name: "Working mode"
            }
            PremiumButton {
                text: window.dark ? "Light" : "Dark"
                onClicked: window.dark = !window.dark
                Accessible.name: "Switch theme"
            }
            PremiumButton {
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
            Layout.preferredWidth: window.compact ? 190 : 264
            Layout.minimumWidth: 160
            Layout.fillHeight: true
            radius: 14
            gradient: Gradient { GradientStop { position: 0; color: window.dark ? "#D91A2945" : "#E6F4EEFF" } GradientStop { position: 1; color: window.dark ? "#E60B172C" : "#E6EAF9F8" } }
            border.color: window.panelBorder
            ScrollView {
                id: sidebarScroll
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded; width: 7; contentItem: Rectangle { radius: 3; color: window.panelBorder; implicitWidth: 5 } }
                anchors.fill: parent
                anchors.margins: 12
                contentWidth: availableWidth
                clip: true
                ColumnLayout {
                    width: Math.max(0, sidebarScroll.availableWidth)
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
                                delegate: PremiumButton {
                                    required property string modelData
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 32
                                    visible: window.moduleQuery.length === 0 || modelData.toLowerCase().indexOf(window.moduleQuery.toLowerCase()) >= 0
                                    text: modelData
                                    font.pixelSize: 13
                                    contentItem: RowLayout {
                                        spacing: 9
                                        Rectangle { Layout.preferredWidth: 3; Layout.preferredHeight: 19; radius: 2; color: window.activeModule === modelData ? window.accent : "transparent" }
                                        Rectangle { Layout.preferredWidth: 24; Layout.preferredHeight: 24; radius: 7; color: window.raised; ModuleGlyph { anchors.centerIn: parent; width: 17; height: 17; glyph: Math.max(0, ["Overview","Data Hub","Data Analysis","Preprocessing","Model Selection","Hyperparameter Optimization","AutoML","Training Studio","Model Arena","Explainable AI","Robustness Lab","Fairness Lab","Uncertainty Lab","Experiments","Reports","Settings & Diagnostics"].indexOf(modelData)); ink: window.moduleHue(modelData) } }
                                        Label { text: modelData; color: window.textMain; font.weight: window.activeModule === modelData ? Font.DemiBold : Font.Normal; Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 12 }
                                    }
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
            gradient: Gradient { GradientStop { position: 0; color: window.dark ? "#D91A2945" : "#E6F4EEFF" } GradientStop { position: 1; color: window.dark ? "#E60B172C" : "#E6EAF9F8" } }
            border.color: window.panelBorder
            Rectangle {
                id: stickyContext
                visible: ["Data Hub", "Data Analysis", "Preprocessing"].indexOf(window.activeModule) >= 0 && !!window.activeVault
                anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
                anchors.margins: 12; height: stickyLabel.implicitHeight + 16
                radius: 8; color: window.dark ? "#182D43" : "#E5F5F4"
                border.color: window.panelBorder
                Label {
                    id: stickyLabel
                    anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                    anchors.leftMargin: 10; anchors.rightMargin: 10
                    wrapMode: Text.Wrap; color: window.textMain; font.bold: true
                    text: "TRAIN ONLY · " + window.activeAudit.train_rows + " train · " + window.activeAudit.validation_rows + " validation + " + window.activeAudit.test_rows + " test locked · " + window.activeVault.slice(0,12)
                }
            }
            ScrollView {
                id: workspaceScroll
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded; width: 7; contentItem: Rectangle { radius: 3; color: window.panelBorder; implicitWidth: 5 } }
                anchors.fill: parent
                anchors.margins: window.compact ? 12 : 20
                anchors.topMargin: stickyContext.visible ? stickyContext.height + 24 : (window.compact ? 12 : 20)
                contentWidth: availableWidth
                clip: true
                ColumnLayout {
                    width: Math.max(0, workspaceScroll.availableWidth)
                    spacing: 10
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            Label { text: window.activeModule; font.bold: true; font.pixelSize: window.compact ? 24 : 32; color: window.textMain; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            Label { text: "Research workspace  /  " + appBridge.mode + (projectBridge.loaded && projectBridge.mode!==appBridge.mode ? " (session view)" : ""); color: window.textMuted; font.pixelSize: 12; Layout.fillWidth:true; wrapMode:Text.Wrap }
                        }
                        Label { text: "●  NATIVE DESKTOP"; color: window.positive; font.bold: true; font.pixelSize: 10; visible: !window.mobileLayout }
                    }
                    SurfaceCard {
                        visible: ["Data Hub","Data Analysis","Preprocessing"].indexOf(window.activeModule) >= 0
                        Layout.fillWidth: true
                        Layout.preferredHeight: flowGuide.implicitHeight + 24
                        ColumnLayout {
                            id: flowGuide
                            anchors.fill: parent; anchors.margins: 12; spacing: 8
                            GridLayout {
                                Layout.fillWidth: true; columns: width < 480 ? 1 : 3
                                Repeater {
                                    model: ["Data Hub", "Data Analysis", "Preprocessing"]
                                    delegate: PremiumButton {
                                        required property string modelData
                                        Layout.fillWidth: true
                                        text: modelData === "Data Hub" ? "1 · Prepare & protect" : modelData === "Data Analysis" ? "2 · Explore training data" : "3 · Prepare inner CV"
                                        highlighted: window.activeModule === modelData
                                        enabled: modelData === "Data Hub" || !!window.activeVault
                                        onClicked: appBridge.navigate(modelData)
                                    }
                                }
                            }
                            Label {
                                Layout.fillWidth: true; wrapMode: Text.Wrap; textFormat: Text.PlainText
                                color: window.activeVault ? window.positive : window.textMuted
                                text: window.activeVault ? "TRAIN ONLY  |  " + window.activeAudit.train_rows + " training rows  ·  " + window.activeAudit.validation_rows + " validation + " + window.activeAudit.test_rows + " test locked  ·  " + window.activeVault.slice(0,12) : "Select or create a project, enable Trusted Local Research, then protect a dataset before analysis."
                            }
                            GridLayout {
                                visible: scientificBridge.trustedLocal && window.sealedVaultList.length > 0
                                Layout.fillWidth: true; columns: width < 500 ? 1 : 2
                                ProjectCombo {
                                    id: recoveredVault; objectName: "recoveredVaultPicker"
                                    Layout.fillWidth: true; model: window.sealedVaultList
                                    currentIndex: window.activeVault ? window.sealedVaultList.indexOf(window.activeVault) : -1
                                    displayText: currentText ? "Sealed dataset " + currentText.slice(0,16) : "Select sealed dataset"
                                    Accessible.name: "Saved sealed datasets in current revision"
                                }
                                PremiumButton {
                                    text: "Change sealed dataset"; Layout.fillWidth: true
                                    enabled: recoveredVault.currentText.length > 0 && recoveredVault.currentText!==window.activeVault && !analysisPoll.running && !actionLayout.batchRun.running && !prep.cvJob
                                    onClicked: {
                                        guided.resetStage()
                                        if (window.activateVault(recoveredVault.currentText)) guided.step=3
                                        else guided.outcome = {status:"REJECTED",message:"Dataset verification failed."}
                                    }
                                }
                            }
                        }
                    }
                    SurfaceCard {
                        objectName: "s002ScientificWorkspace"
                        visible: window.activeModule === "Data Hub" || window.activeModule === "Data Analysis"
                        Layout.fillWidth: true
                        Layout.preferredHeight: scientificWorkspace.implicitHeight + 28
                        ColumnLayout {
                            id: scientificWorkspace
                            anchors.fill: parent; anchors.margins: 14
                            spacing: 10
                            Label { text: window.activeModule === "Data Hub" ? "DATASET REGISTRY" : "SCIENTIFIC ANALYSIS"; color: window.accent; font.bold: true; Layout.fillWidth: true }
                            Label { text: scientificBridge.trustedLocal ? "TRUSTED LOCAL RESEARCH — no verified OS isolation" : "BLOCKED — verified OS isolation required"; color: window.dark ? "#FCA5A5" : "#991B1B"; font.bold: true; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            CheckBox { text: "Enable trusted local research (trusted files only)"; checked: scientificBridge.trustedLocal; onToggled: scientificBridge.setTrustedLocal(checked) }
                            Label { text: window.activeVault ? "✓ Sealed dataset ready" : (guided.info.status === "READY" ? "Dataset preview ready — confirm roles, keys and split below" : "Step 1: Choose a trusted dataset"); color: window.textMuted; Layout.fillWidth: true }
                            ColumnLayout {
                                id: guided
                                objectName: "guidedImportPanel"
                                visible: window.activeModule === "Data Hub"
                                Layout.fillWidth: true
                                property var info: ({})
                                property var outcome: ({})
                                property url csvUrl
                                property url validationUrl
                                property url testUrl
                                property url custodyFolder
                                property var validationInfo: scientificBridge.trustedLocal && validationUrl.toString() ? scientificBridge.publicKeyInfo(validationUrl) : ({})
                                property var testInfo: scientificBridge.trustedLocal && testUrl.toString() ? scientificBridge.publicKeyInfo(testUrl) : ({})
                                property bool keysReady: (custodyMode !== "local" || keyConsent.checked) && validationInfo.status === "READY" && testInfo.status === "READY" && validationInfo.fingerprint !== testInfo.fingerprint
                                property int roleVersion: 0
                                property string custodyMode: "local"
                                property bool splitExpanded: true
                                function resetStage() {
                                    step=0; info=({}); outcome=({}); csvUrl=""; validationUrl=""; testUrl=""; keyStatus=""; custodyFolder=""
                                    keyConsent.checked=false
                                }
                                function selectDataset(url) {
                                    window.clearActiveDataset(); csvUrl=url; info=scientificBridge.inspectCsv(url,delimiter.currentText,sheetName.text)
                                    outcome=({}); step=0; roleVersion++
                                }
                                function countRole(role) {
                                    var v=roleVersion, count=0
                                    for(var i=0;i<schemaRows.count;i++) { var r=schemaRows.itemAt(i); if(r && r.roleValue===role) count++ }
                                    return count
                                }
                                property bool rolesReady: countRole("feature")>0 && countRole("target")===1
                                DropArea {
                                    visible: guided.step === 0
                                    Layout.fillWidth: true; Layout.preferredHeight: 156
                                    enabled: scientificBridge.trustedLocal && projectBridge.loaded && !prep.cvJob
                                    onDropped: function(drop) {
                                        if (drop.hasUrls && drop.urls.length === 1) guided.selectDataset(drop.urls[0])
                                    }
                                    Rectangle { anchors.fill: parent; radius: 8; color: parent.containsDrag ? window.accent : "transparent"; border.color: window.accent
                                        Column { anchors.centerIn: parent; spacing: 8
                                            Label { anchors.horizontalCenter: parent.horizontalCenter; text: "⇧"; font.pixelSize: 30; color: window.accent }
                                            Label { anchors.horizontalCenter: parent.horizontalCenter; text: "Drop one trusted CSV, XLSX or Parquet file here"; color: window.textMain }
                                        }
                                    }
                                }
                                FileDialog { id: csvDialog; nameFilters: ["Datasets (*.csv *.xlsx *.parquet)"]; onAccepted: guided.selectDataset(selectedFile) }
                                FolderDialog {
                                    id: keyFolder
                                    title: "Choose private local storage (not cloud or shared folders)"
                                    onAccepted: { guided.custodyFolder=selectedFolder; keyPasswordDialog.open() }
                                }
                                Dialog {
                                    id: keyPasswordDialog
                                    title: "Create encrypted custodian keys"
                                    modal: true; anchors.centerIn: Overlay.overlay
                                    width: Math.min(window.width - 32, 520)
                                    standardButtons: Dialog.Cancel
                                    onOpened: { revealCustody.checked=false; passValidation.clear(); passTest.clear(); confirmValidation.clear(); confirmTest.clear() }
                                    onClosed: { passValidation.clear(); passTest.clear(); confirmValidation.clear(); confirmTest.clear(); keyConsent.checked=false }
                                    function generateKeys() {
                                        var result = scientificBridge.createProtectedKeys(guided.custodyFolder,passValidation.text,passTest.text,keyConsent.checked)
                                        guided.keyStatus = result.status === "READY" ? "Encrypted keys created. " + result.protection + "\nFolder: " + result.directory : (result.message || result.status)
                                        if(result.status === "READY") { guided.validationUrl=result.validation; guided.testUrl=result.test; keyPasswordDialog.close() }
                                    }
                                    contentItem: ColumnLayout {
                                        spacing: 8
                                        Label { text: "Use two different passphrases (12–128 characters). Keep them and the encrypted private keys separately. Lost keys/passphrases cannot be recovered."; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                        Label { text: "Validation passphrase"; color: window.textMain }
                                        TextField { id: passValidation; Layout.fillWidth: true; placeholderText: "Validation passphrase"; echoMode: revealCustody.checked ? TextInput.Normal : TextInput.Password; maximumLength: 128 }
                                        Label { text: "Confirm validation passphrase"; color: window.textMain }
                                        TextField { id: confirmValidation; Layout.fillWidth: true; placeholderText: "Repeat validation passphrase"; echoMode: revealCustody.checked ? TextInput.Normal : TextInput.Password; maximumLength: 128 }
                                        Label { text: "Test passphrase"; color: window.textMain }
                                        TextField { id: passTest; Layout.fillWidth: true; placeholderText: "Test passphrase"; echoMode: revealCustody.checked ? TextInput.Normal : TextInput.Password; maximumLength: 128 }
                                        Label { text: "Confirm test passphrase"; color: window.textMain }
                                        TextField { id: confirmTest; Layout.fillWidth: true; placeholderText: "Repeat test passphrase"; echoMode: revealCustody.checked ? TextInput.Normal : TextInput.Password; maximumLength: 128 }
                                        CheckBox { id: revealCustody; text: "Show passphrases"; checked: false }
                                        Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: window.textMain; text: guided.keyStatus }
                                        Label { Layout.fillWidth: true; wrapMode: Text.Wrap; color: window.textMuted; text: passValidation.text.length<12 || passTest.text.length<12 ? "Both passphrases need at least 12 characters." : passValidation.text===passTest.text ? "Use different passphrases." : passValidation.text!==confirmValidation.text || passTest.text!==confirmTest.text ? "Repeat each passphrase exactly." : "Passphrases ready." }
                                        PremiumButton { objectName: "generateProtectedKeys"; Layout.fillWidth: true; text: "Generate encrypted keys"; enabled: passValidation.text.trim().length>0 && passTest.text.trim().length>0 && passValidation.text.length>=12 && passTest.text.length>=12 && passValidation.text===confirmValidation.text && passTest.text===confirmTest.text && passValidation.text!==passTest.text; onClicked: keyPasswordDialog.generateKeys() }
                                    }
                                }
                                FileDialog { id: custodyPrivateDialog; title:"Select private PEM for local pair check"; nameFilters:["PEM keys (*.pem)"]; onAccepted: { custodyVerify.privateUrl=selectedFile; custodyVerify.open() } }
                                Dialog {
                                    id: custodyVerify
                                    property url privateUrl
                                    title:"Verify key pair · no holdout access"
                                    modal:true; anchors.centerIn: Overlay.overlay
                                    width: Math.min(window.width - 32, 480)
                                    standardButtons: Dialog.Ok | Dialog.Cancel
                                    onAccepted: {
                                        var result=scientificBridge.verifyCustodyPair(privateUrl,verifyRole.currentIndex===0?guided.validationUrl:guided.testUrl,verifyPassword.text)
                                        guided.keyStatus=result.status==="MATCH" ? "Key pair verified: "+result.fingerprint : (result.message || result.status)
                                    }
                                    onClosed: verifyPassword.clear()
                                    contentItem: ColumnLayout {
                                        Label { text:"Select matching public key and enter its passphrase (leave empty for a legacy unencrypted key only)."; Layout.fillWidth:true; wrapMode:Text.Wrap; color:window.textMain }
                                        ProjectCombo { id:verifyRole; model:["Validation","Test"]; Layout.fillWidth:true }
                                        TextField { id:verifyPassword; placeholderText:"Private key passphrase"; echoMode:TextInput.Password; Layout.fillWidth:true }
                                    }
                                }
                                property string keyStatus: ""
                                property int step: 0
                                GridLayout {
                                    Layout.fillWidth: true; columns: width < 500 ? 2 : 4
                                    Repeater {
                                        model: ["1. Upload", "2. Data roles", "3. Protect & split", "4. Preview"]
                                        delegate: PremiumButton {
                                            required property int index
                                            required property string modelData
                                            text: (guided.step === index ? "● " : (guided.step > index ? "✓ " : "")) + modelData
                                            highlighted: guided.step === index
                                            Layout.fillWidth: true
                                            enabled: !prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running && (index === 0 || (index === 1 && guided.info.status === "READY" && !window.activeVault) || (index === 2 && guided.rolesReady && !window.activeVault) || (index === 3 && window.activeVault !== ""))
                                            onClicked: { if(index===0 && window.activeVault) { window.clearActiveDataset(); guided.resetStage() }; guided.step = index }
                                        }
                                    }
                                }
                                FileDialog { id: validationDialog; nameFilters: ["Public PEM keys (*.pem)"]; onAccepted: guided.validationUrl = selectedFile }
                                FileDialog { id: testDialog; nameFilters: ["Public PEM keys (*.pem)"]; onAccepted: guided.testUrl = selectedFile }
                                RowLayout {
                                    TextField { id: newProject; placeholderText: "Research project name"; Layout.fillWidth: true; visible: !projectBridge.loaded }
                                    PremiumButton { text: "Create project"; visible: !projectBridge.loaded; enabled: newProject.text.trim().length > 0; onClicked: projectBridge.create(newProject.text, appBridge.mode) }
                                    Label { text: projectBridge.loaded ? "Project: " + projectBridge.name : ""; color: window.textMain; Layout.fillWidth: true }
                                    PremiumButton { text: "Change project"; visible: projectBridge.loaded; enabled: !prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running; onClicked: appBridge.navigate("Overview") }
                                }
                                GridLayout {
                                    visible: guided.step === 0; Layout.fillWidth:true; columns:width<620?1:2
                                    PremiumButton { text: "Browse dataset"; enabled: scientificBridge.trustedLocal && projectBridge.loaded && !prep.cvJob; onClicked: csvDialog.open() }
                                    ProjectCombo { id: delimiter; model: [",", ";", "\t"]; onActivated: if (guided.csvUrl.toString()) guided.selectDataset(guided.csvUrl) }
                                    TextField { id: sheetName; text: "Sheet1"; placeholderText: "XLSX worksheet"; onEditingFinished: if (guided.csvUrl.toString()) guided.selectDataset(guided.csvUrl) }
                                    Label { text: guided.info.status || "Select a trusted dataset"; color: window.textMuted }
                                }
                                Label { visible: guided.step < 3; text: guided.info.status === "READY" ? guided.info.rows + " rows · " + guided.info.columns.length + " columns · " + guided.info.missing + " missing cells — confirm roles and types" : (guided.info.message || ""); color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                PremiumButton { objectName:"continueRoles"; text: "Continue to data roles"; highlighted: true; visible: guided.step === 0 && guided.info.status === "READY"; onClicked: guided.step = 1 }
                                GridLayout {
                                    visible: guided.step === 1; Layout.fillWidth:true; columns:width<600?1:3
                                    Label { text: "Step 2: Confirm column roles and types"; color: window.accent; font.bold: true; Layout.fillWidth: true }
                                    PremiumButton { text: "Select numeric features"; onClicked: { for (var i=0;i<schemaRows.count;i++) { var r=schemaRows.itemAt(i); if(r.roleValue === "ignore" && ["integer","float"].indexOf(r.kindValue)>=0) r.setRole("feature") } } }
                                    PremiumButton { text: "Clear features"; onClicked: { for(var i=0;i<schemaRows.count;i++) { var r=schemaRows.itemAt(i); if(r.roleValue === "feature") r.setRole("ignore") } } }
                                }
                                TextField { id: roleSearch; visible: guided.step === 1; Layout.fillWidth: true; placeholderText: "Find column by name" }
                                Repeater {
                                    id: schemaRows
                                    onCountChanged: guided.roleVersion++
                                    model: guided.info.columns || []
                                    delegate: GridLayout {
                                        required property int index
                                        required property string modelData
                                        columns: width<480?2:4
                                        visible: guided.step === 1 && modelData.toLowerCase().indexOf(roleSearch.text.toLowerCase()) >= 0
                                        property string roleValue: rolePicker.currentText
                                        onRoleValueChanged: guided.roleVersion++
                                        function setRole(value) { rolePicker.currentIndex = rolePicker.model.indexOf(value) }
                                        property string kindValue: kindPicker.currentText
                                        Layout.fillWidth: true
                                        Label { text: modelData; textFormat: Text.PlainText; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                        Label { text: (guided.info.column_missing || [])[index] + " missing"; color: window.textMuted }
                                        ProjectCombo { id: rolePicker; objectName:"rolePicker_"+index; Layout.minimumWidth: 100; Layout.preferredWidth: 125; model: ["ignore", "feature", "target", "id", "group", "time", "sensitive"]; onActivated: if (currentText==="id") kindPicker.currentIndex=0 }
                                        ProjectCombo { id: kindPicker; Layout.minimumWidth: 95; Layout.preferredWidth: 120; model: ["text", "integer", "float", "boolean", "datetime", "category"]; currentIndex: Math.max(0, model.indexOf(guided.info.kinds[index])) }
                                    }
                                }
                                Label { visible: guided.step===1; Layout.fillWidth:true; wrapMode:Text.Wrap; color:guided.rolesReady?window.positive:window.textMuted; text:guided.countRole("target")+" target · "+guided.countRole("feature")+" features. Select exactly one target and at least one feature." }
                                PremiumButton { objectName:"continueProtection"; text: "Continue to data protection"; visible: guided.step === 1; enabled:guided.rolesReady; highlighted:true; onClicked: guided.step = 2 }
                                Label { visible: guided.step === 2; text: "Step 3: Protect validation and test data"; color: window.accent; font.bold: true }
                                Label { visible:guided.step===2; Layout.fillWidth:true; wrapMode:Text.Wrap; color:window.textMuted; text:"Option A: generate two encrypted local keys. Option B: select public PEMs supplied by separate custodians. Only the public keys are used to seal data." }
                                RowLayout {
                                    visible: guided.step === 2; Layout.fillWidth: true
                                    PremiumButton { Layout.fillWidth: true; text: "A · Encrypted local keys"; highlighted: guided.custodyMode === "local"; onClicked: { if (guided.custodyMode !== "local") { guided.validationUrl=""; guided.testUrl=""; guided.custodyMode="local"; guided.keyStatus=""; guided.custodyFolder=""; keyConsent.checked=false } } }
                                    PremiumButton { Layout.fillWidth: true; text: "B · Independent custodian PEMs"; highlighted: guided.custodyMode === "external"; onClicked: { if (guided.custodyMode !== "external") { guided.validationUrl=""; guided.testUrl=""; guided.custodyMode="external"; guided.keyStatus=""; guided.custodyFolder=""; keyConsent.checked=false } } }
                                }
                                CheckBox { visible: guided.step === 2 && guided.custodyMode === "local"; id: keyConsent; objectName: "localCustodyConsent"; text: "I accept local research custody; use private local storage."; enabled: scientificBridge.trustedLocal }
                                PremiumButton { visible: guided.step === 2 && guided.custodyMode === "local"; text: "Create encrypted local keys"; enabled: scientificBridge.trustedLocal && keyConsent.checked; onClicked: keyFolder.open() }
                                Label { visible: guided.step === 2 && guided.keyStatus.length>0; text: guided.keyStatus; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.WrapAnywhere; textFormat: Text.PlainText }
                                Repeater {
                                    model: guided.step===2 && guided.custodyMode === "external" ? [{role:"Validation",info:guided.validationInfo},{role:"Test",info:guided.testInfo}] : []
                                    delegate: ColumnLayout {
                                        required property var modelData
                                        Layout.fillWidth:true
                                        PremiumButton { text:"Choose "+modelData.role+" public key"; Layout.fillWidth:true; enabled:scientificBridge.trustedLocal; onClicked: if(modelData.role==="Validation") validationDialog.open(); else testDialog.open() }
                                        Label { Layout.fillWidth:true; wrapMode:Text.WrapAnywhere; textFormat:Text.PlainText; color:modelData.info.status==="READY"?window.positive:window.textMuted; text:modelData.info.status==="READY" ? modelData.info.bits+"-bit RSA · "+modelData.info.path+"\nSHA-256: "+modelData.info.fingerprint : (modelData.info.message || "Not selected") }
                                    }
                                }
                                PremiumButton { visible:guided.step===2 && guided.keysReady; text:"Verify private/public key pair"; enabled: guided.custodyMode === "local"; onClicked:custodyPrivateDialog.open() }
                                Label { visible:guided.step===2 && !guided.keysReady; Layout.fillWidth:true; wrapMode:Text.Wrap; color:window.textMuted; text:"Two valid, different public keys are required." }
                                PremiumButton { visible: guided.step === 2; text: guided.splitExpanded ? "Hide split settings" : "Show split settings"; onClicked: guided.splitExpanded = !guided.splitExpanded }
                                GridLayout {
                                    visible: guided.step === 2 && guided.splitExpanded; Layout.fillWidth:true; columns: width < 650 ? 2 : 4
                                    Label { text: "Split method"; color: window.textMain }
                                    ProjectCombo { id: splitMethod; objectName:"splitMethod"; model: ["random", "stratified", "group", "temporal"] }
                                    Label { text: "Validation %"; color: window.textMain }
                                    SpinBox { id: validationPct; from: 1; to: 90; value: 15; editable: false }
                                    Label { text: "Test %"; color: window.textMain }
                                    SpinBox { id: testPct; from: 1; to: 90; value: 15; editable: false }
                                    Label { text: "Seed"; color: window.textMain }
                                    SpinBox { id: splitSeed; from: 0; to: 2147483647; value: 42; editable: true; enabled: splitMethod.currentText !== "temporal" }
                                }
                                Label { visible: guided.step === 2; text: "Train: " + Math.max(0,100-validationPct.value-testPct.value) + "% · " + (guided.custodyMode === "local" ? "Local custody" : "Independent custodian public keys") + " · Temporal requires sorted numeric timestamps · No private keys used for sealing."; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                                Label { visible: guided.step === 2 && validationPct.value + testPct.value >= 100; text: "Validation and test must leave a positive training fraction."; color: window.textMain; wrapMode: Text.Wrap; Layout.fillWidth: true }
                                RowLayout {
                                    visible: guided.step === 2 && validationPct.value + testPct.value < 100
                                    Layout.fillWidth: true; spacing: 2
                                    Repeater {
                                        model: [{name:"Train",pct:100-validationPct.value-testPct.value,ink:window.positive},{name:"Validation",pct:validationPct.value,ink:window.purple},{name:"Test",pct:testPct.value,ink:window.accent}]
                                        delegate: Rectangle {
                                            required property var modelData
                                            Layout.fillWidth: true; Layout.preferredWidth: modelData.pct * 8; Layout.preferredHeight: 28; radius: 5
                                            color: window.raised; border.color: modelData.ink
                                            Label { anchors.centerIn: parent; text: modelData.pct+"%"; color: window.textMain }
                                        }
                                    }
                                }
                                PremiumButton {
                                    visible: guided.step === 2
                                    objectName:"sealDataset"
                                    text: "Import & seal dataset"
                                    highlighted:true; Layout.fillWidth:true
                                    enabled: scientificBridge.trustedLocal && projectBridge.loaded && guided.info.status === "READY" && guided.rolesReady && guided.keysReady && validationPct.value + testPct.value < 100 && (splitMethod.currentText!=="group" || guided.countRole("group")===1) && (splitMethod.currentText!=="temporal" || guided.countRole("time")===1) && !analysisPoll.running && !actionLayout.batchRun.running && !prep.cvJob
                                    onClicked: {
                                        var roles = [], kinds = [], features = []
                                        for (var i=0; i<schemaRows.count; i++) { var item=schemaRows.itemAt(i); roles.push(item.roleValue); kinds.push(item.kindValue); if(item.roleValue === "feature") features.push(guided.info.columns[i]) }
                                        guided.outcome = scientificBridge.guidedImport(guided.csvUrl, guided.info.sha256, JSON.stringify(roles), JSON.stringify(kinds), guided.validationUrl, guided.testUrl, delimiter.currentText, sheetName.text, splitMethod.currentText, validationPct.value, testPct.value, splitSeed.value, guided.validationInfo.fingerprint, guided.testInfo.fingerprint)
                                        if (guided.outcome.status === "COMPLETED") { window.refreshDatasets(); if(window.activateVault(guided.outcome.result.vault)) guided.step=3; else guided.outcome={status:"REJECTED",message:"Dataset sealed but scope verification failed."} }
                                    }
                                }
                                ColumnLayout {
                                    visible:guided.step===3 && window.activeVault!==""
                                    Layout.fillWidth:true
                                    Label { text:"Custodian binding · holdouts remain locked"; color:window.accent; font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                    Repeater {
                                        model:window.activeAudit.custodians||[]
                                        delegate:Label {
                                            required property int index
                                            required property string modelData
                                            text:(index===0?"Validation":"Test")+" public key SHA-256: "+modelData
                                            Layout.fillWidth:true; wrapMode:Text.WrapAnywhere; textFormat:Text.PlainText; color:window.textMuted
                                        }
                                    }
                                    Label { text:"Keep the encrypted private keys and separate passphrases offline. Do not include them in project backups or Git/Drive source packages."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                }
                                GridLayout {
                                    visible:guided.step===3 && window.activeVault!==""
                                    Layout.fillWidth:true; columns:width<500?1:2
                                    PremiumButton { text:"Continue to Data Analysis"; Layout.fillWidth:true; highlighted:true; onClicked:appBridge.navigate("Data Analysis") }
                                    PremiumButton { text:"Prepare preprocessing & CV"; Layout.fillWidth:true; onClicked:appBridge.navigate("Preprocessing") }
                                }
                                Label { text: (guided.outcome.status || "") + " " + (guided.outcome.message || ""); color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            }
                            ColumnLayout {
                                id: trainPreviewPanel
                                visible: window.activeModule === "Data Hub" && guided.step === 3 && window.activeVault !== "" && scientificBridge.trustedLocal
                                Layout.fillWidth: true
                                property var preview: window.activeVault !== "" && scientificBridge.trustedLocal ? scientificBridge.trainPreview(window.activeVault) : ({})
                                Label { text: "TRAIN ONLY — Dataset preview"; color: window.accent }
                                Label { text: trainPreviewPanel.preview.status === "READY" ? "Showing up to 20 rows and 12 columns of " + trainPreviewPanel.preview.total_rows + " training rows" : "Preview unavailable"; color: window.textMuted }
                                ScrollView {
                                    Layout.fillWidth: true; Layout.preferredHeight: 260
                                    clip: true
                                    Column {
                                        spacing: 4
                                        Row {
                                            spacing: 4
                                            Repeater { model: trainPreviewPanel.preview.columns || []; delegate: Label { required property string modelData; width: 130; text: modelData; textFormat: Text.PlainText; elide: Text.ElideRight; color: window.accent } }
                                        }
                                        Repeater {
                                            model: trainPreviewPanel.preview.rows || []
                                            delegate: Row {
                                                id: previewRow
                                                required property var modelData
                                                spacing: 4
                                                Repeater { model: previewRow.modelData; delegate: Label { required property string modelData; width: 130; text: modelData; textFormat: Text.PlainText; elide: Text.ElideRight; color: window.textMain } }
                                            }
                                        }
                                    }
                                }
                            }
                            ProjectCombo {
                                id: v22ModulePicker
                                visible: window.activeModule === "Data Analysis" || mode.currentText === "Expert"
                                objectName: "workbenchModulePicker"
                                Layout.fillWidth: true
                                model: appBridge.dataIntelligenceCatalog.filter(function(m) { return m.workspace === (window.activeModule === "Data Hub" ? "Data Hub" : "Scientific Data Analysis") }).map(function(m) { return m.module })
                                Accessible.name: "Data Intelligence module group"
                            }
                            GridLayout {
                                Layout.fillWidth: true
                                visible: window.activeModule === "Data Analysis" || mode.currentText === "Expert"
                                columns: width < 540 ? 1 : 2
                                Repeater {
                                    model: closurePanel.groups.length ? closurePanel.groups[0].tabs : []
                                    delegate: PremiumButton {
                                        required property int index
                                        required property string modelData
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 42
                                        text: modelData
                                        property bool selected: closureTab.currentIndex === index
                                        Accessible.name: modelData
                                        onClicked: closureTab.currentIndex = index
                                        background: Rectangle {
                                            radius: 9
                                            color: parent.selected ? window.palette.highlight : window.raised
                                            border.color: parent.selected ? window.accent : window.panelBorder
                                            border.width: parent.selected ? 2 : 1
                                        }
                                    }
                                }
                            }
                            PremiumButton {
                                id: researchStudioToggle
                                objectName: "researchStudioToggle"
                                property bool expanded: false
                                visible: window.activeModule === "Data Analysis"
                                Layout.fillWidth: true
                                text: expanded ? "Close Scientific Research Studio" : "Open Scientific Research Studio · V3-A"
                                onClicked: expanded = !expanded
                            }
                            ResearchStudio {
                                visible: window.activeModule === "Data Analysis" && researchStudioToggle.expanded
                                Layout.fillWidth: true
                                bridge: typeof scientificBridge !== "undefined" ? scientificBridge : null
                                project: projectBridge
                                vault: window.activeVault
                                schema: window.activeSchema
                                ink: window.textMain
                                muted: window.textMuted
                                accent: window.accent
                                raised: window.raised
                                borderInk: window.panelBorder
                            }
                            ColumnLayout {
                                id: closurePanel
                                visible: window.activeModule === "Data Analysis" || mode.currentText === "Expert"
                                Layout.fillWidth: true
                                property var groups: appBridge.dataIntelligenceCatalog.filter(function(m) { return m.workspace === (window.activeModule === "Data Hub" ? "Data Hub" : "Scientific Data Analysis") && m.module === v22ModulePicker.currentText })
                                property var advice: scientificBridge.closureAdvice(v22ModulePicker.currentText, closureTab.currentText, closureMode.currentText)
                                Label { visible: mode.currentText === "Expert"; text: "SMART ADVISOR — READ ONLY"; color: window.accent; font.bold: true }
                                ProjectCombo { id: closureTab; visible: mode.currentText === "Expert"; objectName: "workbenchTabPicker"; Layout.fillWidth: true; model: closurePanel.groups.length ? closurePanel.groups[0].tabs : []; Accessible.name: "Analysis subtab" }
                                ProjectCombo { visible: mode.currentText === "Expert"; id: closureMode; Layout.fillWidth: true; model: ["Automatic", "Smart Guided", "Expert"]; Accessible.name: "Advisor mode" }
                                Label { visible: mode.currentText === "Expert"; text: "Status: " + (closurePanel.advice.status || "NOT_QUALIFIED"); color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { visible: mode.currentText === "Expert"; text: "Project methods: " + (closurePanel.advice.project_methods || []).join(", "); color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { visible: mode.currentText === "Expert"; text: "Internal components (unqualified): " + scientificBridge.componentMethods(closureTab.currentText).join(", "); color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Rectangle {
                                    Layout.fillWidth: true; implicitHeight: actionLayout.implicitHeight + 20
                                    radius: 8; color: window.raised; border.color: window.panelBorder
                                    ColumnLayout {
                                        id: actionLayout
                                        objectName:"analysisPanel"
                                        anchors.fill: parent; anchors.margins: 10
                                        property var info: { var profile = scientificBridge.trustedLocal; return scientificBridge.workbenchStatus(closureTab.currentText) }
                                        property var visibleRoutes: mode.currentText !== "Expert" && scientificBridge.trustedLocal && window.activeModule==="Data Analysis" ? (info.routes||[]).filter(function(r){return r.execution_status==="TRUSTED_LOCAL_AVAILABLE" && r.action.indexOf("sealed_")===0}) : (info.routes||[])
                                        property var selected: visibleRoutes[actionPicker.currentIndex] || ({})
                                        property var outcome: ({})
                                        function chooseSafeRoute() {
                                            if (mode.currentText === "Expert" || analysisPoll.running) return
                                            var routes = visibleRoutes
                                            for (var i=0;i<routes.length;i++) if (routes[i].action.indexOf("sealed_") === 0 && routes[i].execution_status === "TRUSTED_LOCAL_AVAILABLE") { actionPicker.currentIndex=i; return }
                                        }
                                        Component.onCompleted: Qt.callLater(chooseSafeRoute)
                                        onInfoChanged: { batchRows = []; batchChecked = false; Qt.callLater(chooseSafeRoute) }
                                        property string routeIdentity: closureTab.currentText + "|" + actionPicker.currentText
                                        onRouteIdentityChanged: { outcome = ({}); analysisJob = ""; analysisPoll.stop(); Qt.callLater(applySuggestion) }
                                        Connections {
                                            target: projectBridge
                                            function onChanged() {
                                                actionLayout.outcome = ({})
                                                actionLayout.analysisJob = ""; analysisPoll.stop(); actionLayout.batchRun=({running:false,rows:[]})
                                                actionLayout.batchRows = []; actionLayout.batchChecked = false
                                                actionParameters.text = "{}"
                                            }
                                        }
                                        Connections {
                                            target: window
                                            function onActiveVaultChanged() {
                                                actionLayout.outcome=({}); analysisPoll.stop(); actionLayout.analysisJob=""
                                                actionLayout.batchRows=[]; actionLayout.batchChecked=false
                                                scientificBridge.detachBatch(); actionLayout.batchRun=({running:false,rows:[]})
                                            }
                                        }
                                        Connections {
                                            target: scientificBridge
                                            function onProfileChanged() { actionLayout.batchRun=({running:false,rows:[]}); actionLayout.outcome=({}); analysisPoll.stop() }
                                        }
                                        property bool automaticMode: mode.currentText === "Automatic"
                                        property int selectedCount: 0
                                        function recountColumns() {
                                            var n=0; for(var i=0;i<analysisColumns.count;i++) { var c=analysisColumns.itemAt(i); if(c && c.checked) n++ }
                                            selectedCount=n
                                        }
                                        property var suggestion: scientificBridge.suggestAnalysisColumns(actionPicker.currentText,window.activeSchema)
                                        function applySuggestion() {
                                            if (!guidedAnalysisMode || analysisPoll.running || batchRun.running) return
                                            var cols=suggestion.columns||[]
                                            for(var i=0;i<analysisColumns.count;i++) {
                                                var c=analysisColumns.itemAt(i); if(c) c.checked=cols.indexOf(c.modelData)>=0
                                            }
                                        }
                                        onSuggestionChanged: Qt.callLater(applySuggestion)
                                        onAutomaticModeChanged: if (automaticMode) Qt.callLater(applySuggestion)
                                        property var cvRows: {
                                            var r = outcome.status === "COMPLETED" ? outcome.result : null
                                            var p = r && r.payload ? r.payload : null
                                            if (!p || !p.scores || !Array.isArray(p.scores))
                                                return []
                                            var rows = []
                                            p.scores.forEach(function(model) {
                                                Object.keys(model.summary || {}).forEach(function(metric) {
                                                    var v = model.summary[metric]
                                                    rows.push({model: model.model, metric: metric, mean: v.mean, sd: v.sample_std})
                                                })
                                            })
                                            return rows
                                        }
                                        property bool guidedAnalysisMode: window.activeModule !== "Data Hub" && window.activeVault !== "" && actionPicker.currentText.indexOf("sealed_") === 0 && (actionLayout.selected.required || []).indexOf("columns") >= 0
                                        property string analysisJob: ""
                                        onAnalysisJobChanged: if (analysisJob === "") analysisPoll.stop()
                                        property var batchRun: ({running:false, rows:[]})
                                        property string batchTab: ""
                                        property var batchRows: []
                                        property bool batchChecked: false
                                        property var scientificView: guidedAnalysisMode && outcome.status === "COMPLETED" && outcome.result ? scientificBridge.analysisPresentation(outcome.result) : ({})
                                        function runGuided() {
                                                    var cols = [], opts = {}
                                                    for (var i=0; i<analysisColumns.count; i++) { var c=analysisColumns.itemAt(i); if(c && c.checked) cols.push(c.modelData) }
                                                    for (var j=0; j<analysisOptions.count; j++) { var o=analysisOptions.itemAt(j); if (!o || (!(actionLayout.automaticMode && o.modelData.default !== "") && !o.validInput)) { actionLayout.outcome = {status: "REJECTED", message: "Enter valid numeric values in the analysis settings."}; return }; opts[o.modelData.name]=actionLayout.automaticMode && o.modelData.default !== "" ? o.modelData.default : o.entered }
                                                    if (!cols.length) { actionLayout.outcome = {status: "REJECTED", message: "Select at least one column."}; return }
                                                    actionLayout.outcome = scientificBridge.guidedAnalysis(closureTab.currentText, actionPicker.currentText, window.activeVault, cols, opts)
                                                    if (actionLayout.outcome.status === "COMPLETED" && actionLayout.outcome.result.job) { actionLayout.analysisJob=actionLayout.outcome.result.job; analysisPoll.start() }
                                                
                                        }
                                        GridLayout {
                                            id: analysisWorkspace
                                            Layout.fillWidth: true
                                            columns: workspaceScroll.width >= 940 ? 2 : 1
                                            columnSpacing: 14
                                            ColumnLayout {
                                                Layout.fillWidth: true
                                                Layout.alignment: Qt.AlignTop
                                                Layout.minimumWidth: 0
                                                Layout.preferredWidth: 320
                                        Label { text: mode.currentText === "Expert" ? "PROJECT WORKBENCH · " + (actionLayout.info.status || "NOT_ROUTED") : "Configure and run analysis"; color: window.accent; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                        ProjectCombo {
                                            id: actionPicker
                                            objectName: "workbenchAction"
                                            onModelChanged: Qt.callLater(actionLayout.chooseSafeRoute)
                                            Layout.fillWidth: true
                                            model: actionLayout.visibleRoutes.map(function(r) { return r.action })
                                            displayText: mode.currentText === "Expert" ? currentText : currentText.replace(/^sealed_/, "").replace(/_/g, " ")
                                            visible: count > 0 && (mode.currentText === "Expert" || (window.activeModule === "Data Analysis" && count > 1))
                                            Accessible.name: "Project operation"
                                            enabled: !analysisPoll.running && !actionLayout.batchRun.running
                                            onActivated: actionParameters.text = "{}"
                                        }
                                        Label { visible: mode.currentText === "Expert"; text: actionLayout.selected.note || actionLayout.info.note || ""; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                        Label { visible: mode.currentText === "Expert" && actionPicker.count > 0; text: "Required: " + (actionLayout.selected.required || []).join(", ") + "\nOptional: " + (actionLayout.selected.optional || []).join(", "); color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                        PremiumButton {
                                            text: "Use current sealed dataset and feature columns"
                                            visible: mode.currentText === "Expert" && window.activeVault !== "" && (actionLayout.selected.required || []).indexOf("vault") >= 0
                                            onClicked: { var args = {vault: window.activeVault}; if ((actionLayout.selected.required || []).indexOf("columns") >= 0) args.columns = window.activeColumns; actionParameters.text = JSON.stringify(args) }
                                        }
                                        Label { visible: !actionLayout.guidedAnalysisMode && mode.currentText !== "Expert" && window.activeModule === "Data Analysis"; text: window.activeVault === "" ? "First import and seal a dataset in Data Hub." : "This method is not available in the current research access profile. Choose another analysis."; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                                        Timer {
                                            id: analysisPoll; interval: 600; repeat: true
                                            onTriggered: {
                                                var r = scientificBridge.analysisStatus(actionLayout.analysisJob)
                                                if (r.status !== "COMPLETED") { actionLayout.outcome = r; stop(); return }
                                                actionLayout.outcome = {status: r.result.state, result: r.result.result, message: r.result.error || ""}
                                                if (["COMPLETED", "FAILED", "CANCELLED"].indexOf(r.result.state) >= 0) {
                                                    stop()
                                                    if (r.result.state === "COMPLETED") Qt.callLater(resultStudio.revealResult)
                                                }
                                            }
                                        }
                                        Timer {
                                            interval: 600; repeat: true; running: actionLayout.batchRun.running === true
                                            onTriggered: actionLayout.batchRun = scientificBridge.pollBatch()
                                        }
                                        PremiumButton {
                                            objectName:"batchRunButton"
                                            text: actionLayout.batchRun.running ? "Batch running: "+actionLayout.batchTab : "Run methods with ready settings"
                                            visible: actionLayout.guidedAnalysisMode && actionLayout.batchChecked
                                            enabled: !prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running && actionLayout.batchRows.some(function(r){return r.status === "READY"})
                                            onClicked: {
                                                var cols = []
                                                for (var i=0;i<analysisColumns.count;i++) { var c=analysisColumns.itemAt(i); if(c && c.checked) cols.push(c.modelData) }
                                                actionLayout.batchTab=closureTab.currentText
                                                actionLayout.batchRun = scientificBridge.startBatch(closureTab.currentText, window.activeVault, cols)
                                            }
                                        }
                                        Repeater {
                                            model: actionLayout.batchTab===closureTab.currentText ? (actionLayout.batchRun.rows || []) : []
                                            delegate: PremiumButton {
                                                required property var modelData
                                                Layout.fillWidth: true
                                                text: modelData.action.replace(/^sealed_/, "").replace(/_/g, " ") + " — " + modelData.status
                                                enabled: modelData.status === "COMPLETED" && !!modelData.result && !actionLayout.batchRun.running
                                                onClicked: { actionLayout.outcome = {status:"COMPLETED", result:modelData.result}; Qt.callLater(resultStudio.revealResult) }
                                            }
                                        }
                                        PremiumButton {
                                            visible:actionLayout.batchRun.running
                                            text:"Stop remaining methods (finish current)"
                                            onClicked:actionLayout.batchRun=scientificBridge.stopBatch()
                                        }
                                        Label {
                                            visible: actionLayout.batchChecked && actionLayout.guidedAnalysisMode
                                            text: actionLayout.batchRows.length ? "Methods on this page — settings and role/type check only, not scientific compatibility" : "Select columns to check available methods."
                                            color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true
                                        }
                                        Repeater {
                                            model: actionLayout.guidedAnalysisMode ? actionLayout.batchRows : []
                                            delegate: Label {
                                                required property var modelData
                                                text: modelData.action.replace(/^sealed_/, "").replace(/_/g, " ") + " — " + (modelData.status === "READY" ? "Settings ready" : modelData.status === "BLOCKED" ? "Access unavailable" : "Settings required: "+(modelData.message||""))
                                                color: window.textMain; wrapMode: Text.Wrap; Layout.fillWidth: true
                                            }
                                        }
                                        ColumnLayout {
                                            visible: actionLayout.guidedAnalysisMode
                                            Layout.fillWidth: true
                                            Label { text: actionLayout.automaticMode ? "Automatic: suggested columns and default settings. Switch to Smart Guided to customize." : actionLayout.suggestion.note || "Select columns"; color: window.textMain; wrapMode: Text.Wrap; Layout.fillWidth: true }
                                            RowLayout {
                                                visible: !actionLayout.automaticMode
                                                PremiumButton { text:"Suggested"; enabled:!analysisPoll.running && !actionLayout.batchRun.running; onClicked:actionLayout.applySuggestion() }
                                                PremiumButton { text: "Select All"; visible: !actionLayout.suggestion.single; enabled: !analysisPoll.running && !actionLayout.batchRun.running; onClicked: { for(var i=0;i<analysisColumns.count;i++) analysisColumns.itemAt(i).checked=true } }
                                                PremiumButton { text: "Clear All"; enabled: !analysisPoll.running && !actionLayout.batchRun.running; onClicked: { for(var i=0;i<analysisColumns.count;i++) analysisColumns.itemAt(i).checked=false } }
                                                TextField { id: columnSearch; placeholderText: "Find column"; Layout.fillWidth: true }
                                                Label { text: actionLayout.selectedCount + " selected"; color: window.accent; font.bold: true }
                                            }
                                            ScrollView {
                                                id: analysisColumnScroll
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: Math.min(180, analysisGrid.implicitHeight + 8)
                                                contentWidth: availableWidth
                                                clip: true
                                            GridLayout {
                                                id: analysisGrid
                                                width: analysisColumnScroll.availableWidth
                                                columns: width < 550 ? 2 : 4
                                                Repeater {
                                                    id: analysisColumns
                                                    onItemAdded: Qt.callLater(actionLayout.recountColumns)
                                                    onItemRemoved: Qt.callLater(actionLayout.recountColumns)
                                                    model: window.activeAnalysisColumns
                                                    delegate: CheckBox { id: analysisColumnChoice; onCheckedChanged: Qt.callLater(actionLayout.recountColumns); required property string modelData; text: modelData; checked: (actionLayout.suggestion.columns || []).indexOf(modelData) >= 0; onToggled: { if (checked && actionLayout.suggestion.single) { for(var i=0;i<analysisColumns.count;i++) { var other=analysisColumns.itemAt(i); if(other && other!==analysisColumnChoice) other.checked=false } } actionLayout.batchRows = []; actionLayout.batchChecked = false } enabled: !actionLayout.automaticMode && !analysisPoll.running && !actionLayout.batchRun.running; visible: modelData.toLowerCase().indexOf(columnSearch.text.toLowerCase()) >= 0; Layout.fillWidth: true }
                                                }
                                            }
                                            }
                                            Repeater {
                                                id: analysisOptions
                                                model: scientificBridge.analysisFields(actionPicker.currentText)
                                                delegate: RowLayout {
                                                    required property var modelData
                                                    property alias entered: optionValue.text
                                                    property bool validInput: optionValue.text.trim().length > 0 && optionValue.acceptableInput
                                                    Label { text: modelData.label || modelData.name; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                                    TextField {
                                                        id: optionValue; objectName:"analysisOption_"+modelData.name; text: modelData.default; Layout.fillWidth: true
                                                        enabled: !analysisPoll.running && !actionLayout.batchRun.running && (!actionLayout.automaticMode || modelData.default === "")
                                                        placeholderText: modelData.kind === "int" ? "Whole number" : "Numeric value"
                                                        validator: RegularExpressionValidator { regularExpression: modelData.kind === "int" ? /[+-]?[0-9]+/ : /[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?/ }
                                                    }
                                                }
                                            }

                                        }
                                        PremiumButton {
                                            objectName: "guidedRunAnalysis"
                                            highlighted: true
                                            visible: actionLayout.guidedAnalysisMode
                                            Layout.fillWidth: true
                                            text: analysisPoll.running ? "Analysis running…" : actionLayout.scientificView.method ? "Re-run Analysis (training data only)" : "Run Analysis (training data only)"
                                            enabled: actionLayout.selectedCount > 0 && !prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running && actionLayout.selected.execution_status === "TRUSTED_LOCAL_AVAILABLE"
                                            onClicked: actionLayout.runGuided()
                                        }
                                        PremiumButton {
                                            objectName:"batchPreviewButton"
                                            text: "Check available analyses"
                                            visible: actionLayout.guidedAnalysisMode
                                            enabled: !analysisPoll.running && !actionLayout.batchRun.running
                                            onClicked: {
                                                var cols = []
                                                for (var i=0; i<analysisColumns.count; i++) { var c=analysisColumns.itemAt(i); if(c && c.checked) cols.push(c.modelData) }
                                                actionLayout.batchRows = cols.length ? scientificBridge.batchPlan(closureTab.currentText, window.activeVault, cols) : []
                                                actionLayout.batchChecked = true
                                            }
                                        }
                                        TextArea {
                                            id: actionParameters
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 90
                                            visible: mode.currentText === "Expert" && !actionLayout.guidedAnalysisMode && actionPicker.count > 0 && actionLayout.info.execution_enabled === true
                                            enabled: visible
                                            text: "{}"
                                            color: window.textMain
                                            font.family: "Consolas"
                                            selectByMouse: true
                                            wrapMode: TextEdit.Wrap
                                            Accessible.name: "Operation parameters JSON"
                                            background: Rectangle { radius: 8; color: window.surface; border.color: window.panelBorder }
                                        }
                                        PremiumButton {
                                            objectName: "workbenchAccessCheck"
                                            visible: mode.currentText === "Expert" && !actionLayout.guidedAnalysisMode && actionPicker.count > 0
                                            text: actionLayout.info.execution_enabled === true ? "Run project operation" : "Check project execution access"
                                            onClicked: actionLayout.outcome = scientificBridge.workbenchExecute(closureTab.currentText, actionPicker.currentText, actionLayout.info.execution_enabled === true ? actionParameters.text : "{}")
                                        }
                                        ColumnLayout {
                                            id:finalPanel
                                            property url privateUrl
                                            visible:mode.currentText==="Expert" && scientificBridge.trustedLocal && actionPicker.currentText==="sealed_final_evaluate"
                                            Layout.fillWidth:true
                                            Label { text:"Encrypted test key · explicit final evaluation only. Requires an existing verified G01–G05 approval. A consumed test cannot be repeated."; Layout.fillWidth:true; wrapMode:Text.Wrap; color:window.textMuted }
                                            TextField { id:finalApproval; placeholderText:"G01–G05 approval identity (64 hex chars)"; Layout.fillWidth:true; maximumLength:64 }
                                            FileDialog {
                                                id:finalKeyFile; title:"Select test custodian private PEM"; nameFilters:["PEM keys (*.pem)"]
                                                onAccepted:finalPanel.privateUrl=selectedFile
                                            }
                                            PremiumButton { text:"Select test private key"; onClicked:finalKeyFile.open(); Layout.fillWidth:true }
                                            TextField { id:finalKeyPath; text:finalPanel.privateUrl.toString(); readOnly:true; Layout.fillWidth:true; placeholderText:"No key selected" }
                                            TextField { id:finalPassword; echoMode:TextInput.Password; placeholderText:"Test key passphrase"; Layout.fillWidth:true }
                                            CheckBox { id:finalConfirm; text:"I explicitly authorize the one-time final test evaluation." }
                                            PremiumButton {
                                                text:"Evaluate once using protected key"; Layout.fillWidth:true
                                                enabled:finalConfirm.checked && finalApproval.text.length===64 && finalKeyPath.text.length>0
                                                onClicked: {
                                                    actionLayout.outcome=scientificBridge.protectedFinal(finalApproval.text,finalPanel.privateUrl,finalPassword.text,finalConfirm.checked)
                                                    finalPassword.clear(); finalConfirm.checked=false
                                                }
                                            }
                                            onVisibleChanged: if(!visible){finalPassword.clear(); finalConfirm.checked=false; finalApproval.clear(); finalPanel.privateUrl=""}
                                        }
                                        Label { objectName: "workbenchAccessResult"; text: (actionLayout.outcome.status || "") + (actionLayout.outcome.message ? " — " + actionLayout.outcome.message : ""); color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap; visible: text.length > 0 }
                                        Label {
                                            visible: actionLayout.cvRows.length > 0
                                            text: "Inner cross-validation · mean ± sample SD"
                                            color: window.accent; font.bold: true
                                        }
                                        Repeater {
                                            model: actionLayout.cvRows
                                            delegate: RowLayout {
                                                required property var modelData
                                                Layout.fillWidth: true
                                                Label { text: modelData.model + " / " + modelData.metric; textFormat: Text.PlainText; Layout.fillWidth: true; color: window.textMain; wrapMode: Text.Wrap }
                                                Label { text: Number(modelData.mean).toPrecision(5) + " ± " + Number(modelData.sd).toPrecision(4); textFormat: Text.PlainText; color: window.accent }
                                            }
                                        }
                                        FileDialog { id: analysisExport; fileMode: FileDialog.SaveFile; nameFilters: ["Scientific receipt (*.json)"]; onAccepted: exportNotice.text = scientificBridge.exportAnalysis(selectedFile, actionLayout.outcome.result) ? "Export saved" : "Export rejected (choose a new file)" }
                                        FileDialog {
                                            id: exportPNGDialog
                                            property int exportDpi: 300
                                            title: "Export verified scientific PNG"
                                            fileMode: FileDialog.SaveFile
                                            nameFilters: ["PNG (*.png)"]
                                            defaultSuffix: "png"
                                            onAccepted: {
                                                var saved = exportDpi === 300
                                                    ? scientificBridge.exportVerified(selectedFile, actionLayout.outcome.result, "png")
                                                    : scientificBridge.exportVerified(selectedFile, actionLayout.outcome.result, "png", exportDpi)
                                                exportNotice.text = saved ? "Verified PNG saved" : "Export rejected (choose a new .png file)"
                                            }
                                        }
                                        FileDialog {
                                            id: exportSVGDialog
                                            title: "Export verified scientific SVG"
                                            fileMode: FileDialog.SaveFile
                                            nameFilters: ["SVG (*.svg)"]
                                            defaultSuffix: "svg"
                                            onAccepted: exportNotice.text = scientificBridge.exportVerified(selectedFile, actionLayout.outcome.result, "svg")
                                                ? "Verified SVG saved" : "Export rejected (choose a new .svg file)"
                                        }
                                        FileDialog {
                                            id: exportPDFDialog
                                            title: "Export verified scientific PDF"
                                            fileMode: FileDialog.SaveFile
                                            nameFilters: ["PDF (*.pdf)"]
                                            defaultSuffix: "pdf"
                                            onAccepted: exportNotice.text = scientificBridge.exportVerified(selectedFile, actionLayout.outcome.result, "pdf")
                                                ? "Verified PDF saved" : "Export rejected (choose a new .pdf file)"
                                        }
                                        FileDialog {
                                            id: exportCSVDialog
                                            title: "Export verified scientific CSV"
                                            fileMode: FileDialog.SaveFile
                                            nameFilters: ["CSV (*.csv)"]
                                            defaultSuffix: "csv"
                                            onAccepted: exportNotice.text = scientificBridge.exportVerified(selectedFile, actionLayout.outcome.result, "csv")
                                                ? "Verified CSV saved" : "Export rejected (choose a new .csv file)"
                                        }
                                            }
                                        ColumnLayout {
                                            id: resultStudio
                                            property int resultTab: 0
                                            function revealResult() {
                                                if (window.activeModule !== "Data Analysis" || !visible) return
                                                resultTab = hasChart ? 0 : 1
                                                var f = workspaceScroll.contentItem
                                                var pos = mapToItem(f.contentItem, 0, 0)
                                                f.contentY = Math.max(0, Math.min(pos.y, f.contentHeight - f.height))
                                            }
                                            property bool hasChart: (actionLayout.scientificView.points || []).length > 0 || (actionLayout.scientificView.matrix || []).length > 0 || (actionLayout.scientificView.boxplot || {}).q1 !== undefined
                                            onVisibleChanged: if (visible) resultTab = hasChart ? 0 : 1
                                            onHasChartChanged: if (visible) resultTab = hasChart ? 0 : 1
                                            visible: window.activeModule === "Data Analysis" || !!actionLayout.scientificView.method
                                            Layout.fillWidth: true
                                            Layout.alignment: Qt.AlignTop
                                            Layout.minimumWidth: 0
                                                Layout.preferredWidth: 680
                                            Label { visible: !actionLayout.scientificView.method; text: "Select an analysis and features, then run the analysis to view verified results."; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                            Label { text: "SCIENTIFIC RESULTS STUDIO"; font.pixelSize: 20; font.bold: true; color: window.accent }
                                            Label { text: "TRAIN ONLY · " + (actionLayout.scientificView.method || ""); color: window.accent; font.bold: true }
                                            Label { text: "Complete cases: " + (actionLayout.scientificView.complete_cases || 0) + " / " + (actionLayout.scientificView.train_rows || 0); color: window.textMain }
                                            RowLayout {
                                                Layout.fillWidth: true
                                                Repeater { model: ["Visualizations", "Statistics", "Smart Advisor", "Export"]; delegate: PremiumButton { required property int index; required property string modelData; Layout.fillWidth: true; text: modelData; highlighted: resultStudio.resultTab === index; onClicked: resultStudio.resultTab=index } }
                                            }
                                            Flow {
                                                visible: resultStudio.resultTab === 3
                                                Layout.fillWidth: true
                                                spacing: 8
                                                PremiumButton { text: "Copy table"; onClicked: exportNotice.text = scientificBridge.copyVerifiedTable(actionLayout.outcome.result) ? "Verified table copied" : "Copy rejected" }
                                                PremiumButton { text: "CSV"; onClicked: exportCSVDialog.open() }
                                                PremiumButton { text: "PNG 300 DPI"; enabled: resultStudio.hasChart; onClicked: { exportPNGDialog.exportDpi = 300; exportPNGDialog.open() } }
                                                PremiumButton { text: "PNG 600 DPI"; enabled: scientificBridge.trustedLocal && resultStudio.hasChart; onClicked: { exportPNGDialog.exportDpi = 600; exportPNGDialog.open() } }
                                                PremiumButton { text: "SVG"; enabled: resultStudio.hasChart; onClicked: exportSVGDialog.open() }
                                                PremiumButton { text: "PDF"; onClicked: exportPDFDialog.open() }
                                            }
                                            PremiumButton { visible: resultStudio.resultTab === 3; text: "Export verified scientific receipt (JSON)"; onClicked: analysisExport.open() }
                                            Label { id: exportNotice; color: window.textMain }
                                            Label { text: "Charts and visual evidence"; color: window.accent; font.bold: true; visible: resultStudio.resultTab === 0 && resultStudio.hasChart }
                                            ScientificPlot {
                                                id: scientificPlot
                                                objectName: "verifiedScientificPlot"
                                                visible: resultStudio.resultTab === 0 && (actionLayout.scientificView.points || []).length > 0
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: visible ? 300 : 0
                                                points: actionLayout.scientificView.points || []
                                                categoryLabels: actionLayout.scientificView.category_labels || []
                                                provenance: actionLayout.scientificView.sha256 || ""
                                                numericX: true
                                                scatter: actionLayout.scientificView.style === "scatter"
                                                bars: actionLayout.scientificView.style === "bar"
                                                xLabel: actionLayout.scientificView.xlabel || ""
                                                yLabel: actionLayout.scientificView.ylabel || ""
                                                caption: actionLayout.scientificView.plot_title || "Verified science"
                                                sourceLabel: "Train-only receipt"
                                                exportAllowed: false
                                                ink: window.textMain; accent: window.accent
                                                surface: window.surface; borderInk: window.panelBorder
                                            }
                                            ScientificPlot {
                                                visible: resultStudio.resultTab === 0 && (actionLayout.scientificView.density || []).length > 0
                                                Layout.fillWidth: true; Layout.preferredHeight: visible ? 300 : 0
                                                points: actionLayout.scientificView.density || []
                                                provenance: actionLayout.scientificView.sha256 || ""
                                                numericX: true; scatter: false
                                                xLabel: actionLayout.scientificView.feature_label || "Training feature value"; yLabel: "Density"
                                                caption: "Gaussian KDE"; sourceLabel: "Train-only receipt"
                                                exportAllowed: false
                                                ink: window.textMain; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                                            }
                                            ScientificPlot {
                                                visible: resultStudio.resultTab === 0 && (actionLayout.scientificView.pp || []).length > 0
                                                Layout.fillWidth: true; Layout.preferredHeight: visible ? 300 : 0
                                                points: actionLayout.scientificView.pp || []
                                                provenance: actionLayout.scientificView.sha256 || ""
                                                numericX: true; scatter: true
                                                xLabel: "Fitted normal probability"; yLabel: "Empirical plotting position"
                                                caption: "Normal P-P (descriptive)"; sourceLabel: "Train-only receipt"
                                                exportAllowed: false
                                                ink: window.textMain; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                                            }
                                            Rectangle {
                                                id: verifiedViolin
                                                visible: resultStudio.resultTab === 0 && density.length > 1
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: visible ? 300 : 0
                                                color: window.surface; border.color: window.panelBorder; radius: 8
                                                property var density: actionLayout.scientificView.density || []
                                                Label { anchors.top: parent.top; anchors.horizontalCenter: parent.horizontalCenter; anchors.topMargin: 8; text: "Violin plot · mirrored Gaussian KDE"; color: window.textMain }
                                                Canvas {
                                                    id: violinCanvas
                                                    anchors.fill: parent; anchors.margins: 32
                                                    onWidthChanged: requestPaint()
                                                    onHeightChanged: requestPaint()
                                                    Connections { target: verifiedViolin; function onDensityChanged() { violinCanvas.requestPaint() } }
                                                    onPaint: {
                                                        var ctx = getContext("2d"); ctx.clearRect(0,0,width,height)
                                                        var d = verifiedViolin.density
                                                        if (d.length < 2) return
                                                        var lo=d[0].x, hi=d[d.length-1].x, peak=0
                                                        for (var i=0;i<d.length;i++) peak=Math.max(peak,d[i].y)
                                                        if (peak<=0 || hi<=lo) return
                                                        ctx.beginPath()
                                                        for (var j=0;j<d.length;j++) {
                                                            var x=width/2 + d[j].y/peak*width*.4
                                                            var y=height*(1-(d[j].x-lo)/(hi-lo))
                                                            if(j===0) ctx.moveTo(x,y); else ctx.lineTo(x,y)
                                                        }
                                                        for(var k=d.length-1;k>=0;k--) ctx.lineTo(width/2-d[k].y/peak*width*.4,height*(1-(d[k].x-lo)/(hi-lo)))
                                                        ctx.closePath(); ctx.fillStyle=window.accent; ctx.globalAlpha=.65; ctx.fill(); ctx.globalAlpha=1
                                                    }
                                                }
                                                Label { anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter; text: "Training feature value · width proportional to density"; color: window.textMain }
                                            }
                                            Rectangle {
                                                id: verifiedBoxPlot
                                                visible: resultStudio.resultTab === 0 && (actionLayout.scientificView.boxplot || {}).q1 !== undefined
                                                Layout.fillWidth: true
                                                Layout.preferredHeight: visible ? 125 : 0
                                                color: window.surface; border.color: window.panelBorder; radius: 8
                                                property var b: actionLayout.scientificView.boxplot || ({})
                                                function pos(v) { var lo=Number(b.low), hi=Number(b.high); return 24 + Math.max(0,width-48) * (!isFinite(lo) || !isFinite(hi) || hi===lo ? 0.5 : (v-lo)/(hi-lo)) }
                                                Label { anchors.top: parent.top; anchors.left: parent.left; anchors.margins: 8; color: window.textMain; text: "Tukey box plot · " + (verifiedBoxPlot.b.outlier_count || 0) + " outliers (count only)" }
                                                Rectangle { x: verifiedBoxPlot.pos(verifiedBoxPlot.b.low || 0); y: 62; width: Math.max(1,verifiedBoxPlot.pos(verifiedBoxPlot.b.high || 0)-x); height: 2; color: window.textMain }
                                                Rectangle { x: verifiedBoxPlot.pos(verifiedBoxPlot.b.q1 || 0); y: 43; width: Math.max(1,verifiedBoxPlot.pos(verifiedBoxPlot.b.q3 || 0)-x); height: 40; color: window.accent; opacity: 0.65 }
                                                Rectangle { x: verifiedBoxPlot.pos(verifiedBoxPlot.b.median || 0); y: 40; width: 2; height: 46; color: window.textMain }
                                                Label { anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.margins: 8; color: window.textMain; text: "Low: " + verifiedBoxPlot.b.low + "    Q1: " + verifiedBoxPlot.b.q1 + "    Median: " + verifiedBoxPlot.b.median + "    Q3: " + verifiedBoxPlot.b.q3 + "    High: " + verifiedBoxPlot.b.high }
                                            }
                                            GridLayout {
                                                visible: resultStudio.resultTab === 0 && (actionLayout.scientificView.matrix || []).length > 0
                                                Layout.fillWidth: true
                                                columns: (actionLayout.scientificView.labels || []).length + 1
                                                columnSpacing: 2; rowSpacing: 2
                                                Repeater {
                                                    model: { var n=(actionLayout.scientificView.labels || []).length; return n ? (n+1)*(n+1) : 0 }
                                                    delegate: Rectangle {
                                                        required property int index
                                                        property int n: actionLayout.scientificView.labels.length
                                                        property int rr: Math.floor(index/(n+1))-1
                                                        property int cc: index%(n+1)-1
                                                        property real coefficient: rr>=0 && cc>=0 ? actionLayout.scientificView.matrix[rr][cc] : 0
                                                        Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.preferredHeight: 28
                                                        color: rr<0 || cc<0 ? "transparent" : Qt.rgba(coefficient<0?0.75:0.08,0.25,coefficient<0?0.15:0.8,0.15+0.8*Math.abs(coefficient))
                                                        Label { anchors.fill: parent; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight; textFormat: Text.PlainText; font.pixelSize: 10; color: rr>=0 && cc>=0 && Math.abs(coefficient)>0.5 ? "white" : window.textMain; text: rr<0 ? (cc<0?"":actionLayout.scientificView.labels[cc]) : (cc<0?actionLayout.scientificView.labels[rr]:coefficient.toFixed(2)) }
                                                        ToolTip.visible: heatHover.containsMouse
                                                        ToolTip.text: rr>=0 && cc>=0 ? actionLayout.scientificView.labels[rr]+" / "+actionLayout.scientificView.labels[cc]+": "+coefficient.toFixed(5) : ""
                                                        MouseArea { id: heatHover; anchors.fill: parent; hoverEnabled: true }
                                                    }
                                                }
                                            }
                                            Label { visible: !!actionLayout.scientificView.method && resultStudio.resultTab === 0 && !resultStudio.hasChart; text: "No chart available for this result. Open the Statistics tab for verified numerical results."; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                            Label { text: "Numerical results"; color: window.accent; font.bold: true; visible: resultStudio.resultTab === 1 && (actionLayout.scientificView.rows || []).length > 0 }
                                            Repeater { model: resultStudio.resultTab === 1 ? (actionLayout.scientificView.rows || []) : []; delegate: RowLayout { required property var modelData; Layout.fillWidth: true; Label { text: modelData.label; textFormat: Text.PlainText; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap } Label { text: modelData.value; textFormat: Text.PlainText; color: window.textMain; Layout.maximumWidth: 280; wrapMode: Text.Wrap } } }
                                            Label { visible: resultStudio.resultTab === 2; text: "Scientific interpretation limits"; color: window.accent; font.bold: true }
                                            Repeater { model: resultStudio.resultTab === 2 ? (actionLayout.scientificView.advice || []) : []; delegate: Label { required property string modelData; text: modelData; textFormat: Text.PlainText; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap } }
                                            Label { visible: resultStudio.resultTab === 2; text: "SMART ADVISOR · METHOD-SPECIFIC, NON-AUTOMATIC"; color: window.accent; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                            Repeater {
                                                model: resultStudio.resultTab === 2 ? (actionLayout.scientificView.advisor_details || []) : []
                                                delegate: Label {
                                                    required property string modelData
                                                    text: modelData; textFormat: Text.PlainText
                                                    color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap
                                                }
                                            }
                                        }
                                        }
                                        ScrollView {
                                            visible: mode.currentText === "Expert" && actionLayout.outcome.status === "COMPLETED" && !actionLayout.scientificView.method
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: visible ? 160 : 0
                                            clip: true
                                            TextArea {
                                                text: parent && actionLayout.outcome.status === "COMPLETED" ? JSON.stringify(actionLayout.outcome.result, null, 2) : ""
                                                textFormat: TextEdit.PlainText
                                                color: window.textMain
                                                readOnly: true
                                                selectByMouse: true
                                                wrapMode: TextEdit.Wrap
                                                font.family: "Consolas"
                                                Accessible.name: "Project operation result"
                                            }
                                        }
                                    }
                                }
                                Label { text: scientificBridge.trustedLocal ? "Only explicitly authorized local train-only routes are available; production execution remains blocked." : "Project-data execution blocked under the current access profile."; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { visible: mode.currentText === "Expert"; text: "Available synthetic demonstrations: " + (closurePanel.advice.available_demonstrations || []).join(", "); color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                property var selectedDemo: ({})
                                onAdviceChanged: selectedDemo = ({})
                                ProjectCombo { id: closureDemoMethod; visible: mode.currentText === "Expert"; Layout.fillWidth: true; model: closurePanel.advice.available_demonstrations || [] }
                                PremiumButton { text: "Run selected synthetic demonstration"; visible: mode.currentText === "Expert"; enabled: closureDemoMethod.currentText.length > 0; onClicked: closurePanel.selectedDemo = scientificBridge.advancedPreview(closureDemoMethod.currentText) }
                                Label { text: closurePanel.selectedDemo.result || ""; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { text: closurePanel.selectedDemo.note || ""; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { visible: mode.currentText === "Expert"; text: "No automatic execution. Production access blocked."; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            }
                            GridLayout {
                                Layout.fillWidth: true
                                columns: width < 420 ? 2 : 4
                                Repeater {
                                    model: ["Samples", "Features", "Missing values", "Completeness"]
                                    delegate: Rectangle {
                                        required property string modelData
                                        Layout.fillWidth: true; Layout.preferredHeight: 66
                                        color: window.raised; radius: 8
                                        ColumnLayout {
                                            anchors.fill: parent; anchors.margins: 8
                                            Label { text: modelData; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                                            Label { text: { var p = trainPreviewPanel.preview; var d = guided.info; var train = window.activeVault !== ""; var n = train ? p.total_rows : d.rows; var c = train ? p.total_columns : (d.columns || []).length; var m = train ? p.missing : d.missing; if (train ? p.status !== "READY" : d.status !== "READY") return "—"; if(modelData === "Samples") return String(n); if(modelData === "Features") return train ? String(p.features) : "Confirm roles"; if(modelData === "Missing values") return String(m); return n*c ? (100*(1-m/(n*c))).toFixed(1)+"%" : "—" } color: window.textMain; font.pixelSize: 20 }
                                        }
                                    }
                                }
                            }
                            RowLayout {
                                visible: false
                                Layout.fillWidth: true
                                PremiumButton { text: "Import dataset"; enabled: false; Layout.fillWidth: true }
                                PremiumButton { text: "Assign roles"; enabled: false; Layout.fillWidth: true }
                            }
                            ProjectCombo {
                                id: scientificView
                                objectName: "s002AnalysisView"
                                visible: syntheticDemo.visible && syntheticDemo.checked
                                Layout.fillWidth: true
                                model: ["Histogram", "KDE", "ECDF", "Normal Q-Q", "Correlation"]
                                Accessible.name: "Scientific analysis view"
                            }
                            CheckBox {
                                id: syntheticDemo
                                visible: mode.currentText === "Expert" && window.activeModule === "Data Analysis"
                                text: "Synthetic demonstration (not project data)"
                                onVisibleChanged: if (!visible) checked = false
                            }
                            ColumnLayout {
                                visible: syntheticDemo.visible && syntheticDemo.checked
                                Layout.fillWidth: true
                                property var overview: visible ? scientificBridge.overview() : ({})
                                id: demoOverview
                                Label { text: "SYNTHETIC SUMMARY — NOT PROJECT DATA"; color: window.accent; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { text: "Rows: " + (demoOverview.overview.rows || 0) + "  |  Features: " + (demoOverview.overview.features || 0) + "  |  Missing: " + (demoOverview.overview.missing || 0); color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Repeater {
                                    model: demoOverview.overview.columns || []
                                    delegate: Label {
                                        required property var modelData
                                        text: modelData.name + " (" + modelData.role + ") — n=" + modelData.count + ", mean=" + Number(modelData.mean).toFixed(2) + ", median=" + Number(modelData.median).toFixed(2) + ", missing=" + modelData.missing
                                        color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap
                                    }
                                }
                            }
                            ColumnLayout {
                                visible: window.activeModule === "Data Analysis" && syntheticDemo.checked
                                Layout.fillWidth: true
                                ProjectCombo { id: advancedMethod; Layout.fillWidth: true; model: ["Dunn", "Power", "Mutual information", "Trend", "Seasonality", "Morlet CWT", "Mean drift", "Isolation Forest", "LOF", "Missingness", "t-SNE", "KS drift", "Fairness rates"] }
                                property var resultData: ({})
                                id: advancedDemo
                                onVisibleChanged: resultData = ({})
                                PremiumButton { text: "Run synthetic advanced analysis"; onClicked: advancedDemo.resultData = scientificBridge.advancedPreview(advancedMethod.currentText) }
                                Label { text: advancedDemo.resultData.result || ""; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { text: advancedDemo.resultData.note || ""; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            }
                            ScientificPlot {
                                property var demoData: syntheticDemo.checked ? scientificBridge.preview(scientificView.currentText) : ({})
                                points: demoData.points || []
                                provenance: demoData.provenance || ""
                                numericX: true
                                scatter: scientificView.currentText === "Normal Q-Q" || scientificView.currentText === "Correlation"
                                exportAllowed: false
                                sourceLabel: "Synthetic demonstration — not project data"
                                visible: syntheticDemo.visible && syntheticDemo.checked
                                Layout.fillWidth: true; Layout.preferredHeight: 280
                                caption: scientificView.currentText
                                ink: window.textMain; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                            }
                            ColumnLayout {
                                id: syntheticAdvisor
                                objectName: "s002SyntheticAdvisor"
                                visible: window.activeModule === "Data Analysis" && syntheticDemo.checked
                                Layout.fillWidth: true
                                property var adviceData: visible ? scientificBridge.advisor(scientificView.currentText) : ({})
                                Label { text: "SMART ADVISOR — SYNTHETIC DEMO"; color: window.accent; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Label { text: "Not project data. No automatic changes."; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                Repeater {
                                    model: syntheticAdvisor.adviceData.messages || []
                                    delegate: Label {
                                        required property string modelData
                                        text: modelData; color: window.textMain; Layout.fillWidth: true; wrapMode: Text.Wrap
                                    }
                                }
                            }
                            Label { visible: window.activeModule === "Data Analysis"; text: "To generate a verified scientific PDF, select a research subtab, run a train-only analysis, and use the PDF button in its results. Synthetic previews cannot be exported as verified results."; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        }
                    }
                    SurfaceCard {
                        objectName:"preprocessingWorkspace"
                        visible: window.activeModule==="Preprocessing"
                        Layout.fillWidth:true
                        Layout.preferredHeight:prep.implicitHeight+28
                        ColumnLayout {
                            id:prep
                            objectName:"preprocessPanel"
                            anchors.fill:parent; anchors.margins:14; spacing:12
                            property var draft:({})
                            property var registration:({})
                            property var cvOutcome:({})
                            property string cvJob:""
                            property var report:({})
                            property var audit:window.activeAudit
                            property var columnOverrides: ({})
                            property var transformPreview: ({})
                            property var studioValidation: ({})
                            function policy() {
                                var result={numeric_imputation:numImpute.currentText,scaling:numScale.currentText,
                                    categorical_imputation:catImpute.currentText,outliers:numClip.currentText,
                                    transformation:numTransform.currentText,columns:prep.columnOverrides,
                                    numeric_order:numOrder.currentText,engineering:featureEngineering.currentText,
                                    selection:featureSelection.currentText}
                                if (temporalEnabled.checked && (prep.audit.split_method==="temporal" || prep.audit.split_method==="rolling")) {
                                    function offsets(s) { return s.split(",").map(function(v){
                                        v=v.trim(); return /^[1-9][0-9]*$/.test(v)?Number(v):0 }) }
                                    result.temporal={features:[temporalFeature.currentText],lags:offsets(temporalLags.text),
                                        windows:offsets(temporalWindows.text),horizon:temporalHorizon.value}
                                }
                                return result
                            }
                            function setColumnOption(name, key, value) {
                                var next = JSON.parse(JSON.stringify(columnOverrides))
                                var entry = Object.prototype.hasOwnProperty.call(next, name) ? next[name] : Object.create(null)
                                if (value === "inherit") delete entry[key]; else entry[key] = value
                                if (Object.keys(entry).length) Object.defineProperty(next,name,{value:entry,enumerable:true,writable:true,configurable:true}); else delete next[name]
                                columnOverrides = next; invalidate()
                            }
                            function columnOption(name,key) {
                                return Object.prototype.hasOwnProperty.call(columnOverrides,name) ? (columnOverrides[name][key] || "inherit") : "inherit"
                            }
                            property var models: problem.currentText==="regression" ? ["dummy","ridge","random_forest"] : ["dummy","logistic","random_forest"]
                            function invalidate() { studioValidation=({}); transformPreview=({}); draft=({}); registration=({}); cvOutcome=({}); cvJob=""; report=({}); preregConfirm.checked=false }
                            Connections { target:window; function onActiveVaultChanged(){ temporalEnabled.checked=false; prep.columnOverrides=({}); prep.invalidate() } }
                            Label { text:"Preprocessing & validation planning"; color:window.accent; font.bold:true; font.pixelSize:18; Layout.fillWidth:true; wrapMode:Text.Wrap }
                            Label { text:"Split and seal first. All transformations are fitted inside the inner training folds, never on validation/test data. The outer holdouts remain locked."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                            PremiumButton { visible:!window.activeVault; text:"Go to Data Hub · protect dataset"; Layout.fillWidth:true; onClicked:appBridge.navigate("Data Hub") }
                            ColumnLayout {
                                visible:window.activeVault!=="" && scientificBridge.trustedLocal
                                Layout.fillWidth:true; spacing:10
                                GridLayout {
                                    Layout.fillWidth:true; columns:width<550?2:3
                                    Repeater {
                                        model:[{name:"TRAIN",value:prep.audit.train_rows||0,color:window.positive},{name:"VALIDATION · LOCKED",value:prep.audit.validation_rows||0,color:window.purple},{name:"TEST · LOCKED",value:prep.audit.test_rows||0,color:window.accent}]
                                        delegate:Rectangle {
                                            required property var modelData
                                            Layout.fillWidth:true; Layout.preferredHeight:66; radius:10
                                            color:window.raised; border.color:modelData.color
                                            ColumnLayout { anchors.fill:parent; anchors.margins:10
                                                Label { text:modelData.name; color:modelData.color; font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                                Label { text:String(modelData.value); color:window.textMain; font.pixelSize:24; font.bold:true }
                                            }
                                        }
                                    }
                                }
                                GridLayout {
                                    id: pipelineWorkspace
                                    Layout.fillWidth: true
                                    columns: workspaceScroll.width >= 940 ? 2 : 1
                                    columnSpacing: 14
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Layout.alignment: Qt.AlignTop
                                        Layout.minimumWidth: 0
                                                Layout.preferredWidth: 420
                                Label { text:"1 · Train-only pipeline audit"; color:window.accent; font.bold:true; font.pixelSize:16 }
                                Label { text:"Target: "+(prep.audit.target?prep.audit.target.name+" ("+prep.audit.target.kind+")":"—")+"   ·   Outer split: "+(prep.audit.split_method||"—"); color:window.textMain; Layout.fillWidth:true; wrapMode:Text.Wrap; textFormat:Text.PlainText }
                                Label { text:"Choose fold-local imputation, clipping, transformation and scaling. Categorical encoding remains one-hot (unknown categories ignored). "; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Label { text:"Pipeline changes invalidate the current CV draft. Register a new plan before execution."; color:window.purple; Layout.fillWidth:true; wrapMode:Text.Wrap; font.bold:true }
                                Label { text:"Numeric pipeline"; color:window.accent; font.bold:true }
                                GridLayout {
                                    columns: width<600?2:4; Layout.fillWidth:true; enabled:!prep.cvJob
                                    Label { text:"Numeric imputation"; color:window.textMuted }
                                    ProjectCombo { id:numImpute; model:["median","mean","most_frequent"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                    Label { text:"Scaling"; color:window.textMuted }
                                    ProjectCombo { id:numScale; model:["standard","robust","minmax","none"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                    Label { text:"Outlier treatment"; color:window.textMuted }
                                    ProjectCombo { id:numClip; model:["none","quantile_clip"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                    Label { text:"Numeric transformation"; color:window.textMuted }
                                    ProjectCombo { id:numTransform; model:["none","signed_log1p"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                    Label { text:"Numeric operation order"; color:window.textMuted }
                                    ProjectCombo { id:numOrder; model:["clip_transform_scale","transform_clip_scale"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                }
                                Label { text:"Feature engineering, selection & categorical pipeline"; color:window.accent; font.bold:true }
                                GridLayout {
                                    columns: width<600?2:4; Layout.fillWidth:true; enabled:!prep.cvJob
                                    Label { text:"Feature engineering"; color:window.textMuted }
                                    ProjectCombo { id:featureEngineering; model:["none","quadratic","interaction"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                    Label { text:"Feature selection (fold-local)"; color:window.textMuted }
                                    ProjectCombo { id:featureSelection; model:["none","variance_zero","variance_001",problem.currentText==="regression"?"f_regression_50":"f_classification_50", "mi_"+problem.currentText+"_50", "embedded_"+problem.currentText, "rfe_"+problem.currentText+"_50"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                    Label { text:"Categorical imputation"; color:window.textMuted }
                                    ProjectCombo { id:catImpute; model:["most_frequent","constant"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                }
                                ColumnLayout {
                                    Layout.fillWidth:true
                                    visible:prep.audit.split_method==="temporal" || prep.audit.split_method==="rolling"
                                    CheckBox {
                                        id:temporalEnabled
                                        text:"Enable horizon-safe lag & rolling features (fold-local)"
                                        enabled:!prep.cvJob
                                        onToggled:prep.invalidate()
                                    }
                                    Label { visible:temporalEnabled.checked; text:"Temporal history comes only from earlier training observations. Validation and test rows cannot contribute to feature history."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                    GridLayout {
                                        visible:temporalEnabled.checked; columns:workspaceScroll.width<1500?2:4; Layout.fillWidth:true; enabled:!prep.cvJob
                                        Label { text:"Numeric source"; color:window.textMuted }
                                        ProjectCombo { id:temporalFeature; model:(prep.audit.features||[]).filter(function(f){return f.kind==="integer" || f.kind==="float"}).map(function(f){return f.name}); Layout.fillWidth:true; onActivated:prep.invalidate() }
                                        Label { text:"Forecast horizon"; color:window.textMuted }
                                        SpinBox { id:temporalHorizon; from:1; to:512; value:1; onValueModified:prep.invalidate() }
                                        Label { text:"Lags (comma-separated)"; color:window.textMuted }
                                        TextField { id:temporalLags; text:"1,2,3"; Layout.fillWidth:true; onTextEdited:prep.invalidate() }
                                        Label { text:"Rolling windows"; color:window.textMuted }
                                        TextField { id:temporalWindows; text:"3,5"; Layout.fillWidth:true; onTextEdited:prep.invalidate() }
                                    }
                                }
                                Label { text:"PIPELINE VALIDATION LAB · Audited unfitted policy"; color:window.accent; font.bold:true; Layout.fillWidth:true }
                                PremiumButton {
                                    text:"Validate pipeline order, feature selection and leakage policy"
                                    Layout.fillWidth:true; enabled:!!window.activeVault && !prep.cvJob
                                    onClicked:prep.studioValidation=scientificBridge.studioPlan(window.activeVault,problem.currentText,cvMethod.currentText,cvMethod.currentText==="walk_forward"?cvGap.value:0,prep.policy())
                                }
                                Label { visible:!!prep.studioValidation.status; Layout.fillWidth:true; wrapMode:Text.Wrap
                                    text:prep.studioValidation.status==="READY"?"Validated unfitted train-only plan · "+prep.studioValidation.audit_sha256:(prep.studioValidation.message||"Rejected")
                                    color:prep.studioValidation.status==="READY"?window.positive:window.purple }
                                Repeater { model:prep.studioValidation.stages||[]; delegate:Label { required property var modelData; text:(modelData.position+1)+" · "+modelData.id+" · inner-train-fold only"; color:window.textMuted; Layout.fillWidth:true } }
                                Repeater { model:(prep.studioValidation.advisor||{}).recommendations||[]; delegate:Label { required property string modelData; text:"Advisor · "+modelData; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap } }
                                CheckBox { id: columnEditor; text:"Customize individual features"; checked:false; enabled:!prep.cvJob }
                                ColumnLayout {
                                    visible:columnEditor.checked; enabled:!prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running; Layout.fillWidth:true
                                    Label { text:"Inherit uses the global strategy. Editing a feature invalidates the CV draft."; color:window.textMuted; wrapMode:Text.Wrap; Layout.fillWidth:true }
                                    PremiumButton { text:"Reset feature overrides"; onClicked:{prep.columnOverrides=({}); prep.invalidate()} }
                                    Repeater {
                                        model:columnEditor.checked ? (prep.audit.features||[]) : []
                                        delegate:ColumnLayout {
                                            id:featureEditor
                                            required property var modelData
                                            property string featureName:modelData.name
                                            property bool numeric:modelData.kind==="integer" || modelData.kind==="float"
                                            Layout.fillWidth:true
                                            Label { text:featureEditor.featureName; textFormat:Text.PlainText; color:window.textMain; font.bold:true; Layout.fillWidth:true; wrapMode:Text.WrapAnywhere }
                                            Repeater {
                                                model:featureEditor.numeric ? [{key:"numeric_imputation",label:"Imputation",choices:["inherit","median","mean","most_frequent"]},{key:"scaling",label:"Scaling",choices:["inherit","standard","robust","minmax","none"]},{key:"outliers",label:"Outliers",choices:["inherit","none","quantile_clip"]},{key:"transformation",label:"Transform",choices:["inherit","none","signed_log1p"]}] : [{key:"categorical_imputation",label:"Imputation",choices:["inherit","most_frequent","constant"]}]
                                                delegate:RowLayout {
                                                    required property var modelData
                                                    Layout.fillWidth:true
                                                    Label { text:modelData.label; color:window.textMuted; Layout.preferredWidth:110 }
                                                    ProjectCombo { model:modelData.choices; Layout.fillWidth:true; currentIndex:Math.max(0,model.indexOf(prep.columnOption(featureEditor.featureName,modelData.key))); onActivated:prep.setColumnOption(featureEditor.featureName,modelData.key,currentText) }
                                                }
                                            }
                                        }
                                    }
                                }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        Layout.alignment: Qt.AlignTop
                                        Layout.minimumWidth: 0
                                                Layout.preferredWidth: 580
                                Label { text:"Before / after · training-only descriptive preview"; color:window.accent; font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Label { text:"Select numeric feature for Before / After comparison"; color:window.accent; font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                ProjectCombo { id:previewFeature; Layout.fillWidth:true; model:(prep.audit.features||[]).filter(function(f){return f.kind==="integer" || f.kind==="float"}).map(function(f){return f.name}); onActivated:prep.transformPreview=({}) }
                                PremiumButton { text:"Preview selected feature (before engineering / selection)"; Layout.fillWidth:true; enabled:previewFeature.count>0 && !prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running; onClicked:prep.transformPreview=scientificBridge.preprocessingPreview(window.activeVault,previewFeature.currentText,prep.policy()) }
                                Label { text:"Descriptive fit on outer training only; CV refits independently in each fold."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Label { visible:prep.transformPreview.status==="REJECTED"; text:prep.transformPreview.message||""; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Repeater {
                                    model:prep.transformPreview.status==="READY"?["count","missing","mean","std","min","max"]:[]
                                    delegate:RowLayout {
                                        required property string modelData
                                        Layout.fillWidth:true
                                        Label { text:modelData; color:window.textMuted; Layout.fillWidth:true }
                                        Label { text:"Before: "+Number(prep.transformPreview.before[modelData]).toPrecision(5); color:window.textMain; Layout.fillWidth:true }
                                        Label { text:"After: "+Number(prep.transformPreview.after[modelData]).toPrecision(5); color:window.textMain; Layout.fillWidth:true }
                                    }
                                }
                                GridLayout {
                                    visible: prep.transformPreview.status === "READY"
                                    Layout.fillWidth: true
                                    columns: workspaceScroll.width >= 1500 ? 2 : 1
                                    Repeater {
                                        model: ["before", "after"]
                                        delegate: ScientificPlot {
                                            required property string modelData
                                            Layout.fillWidth: true
                                            Layout.preferredHeight: 300
                                            points: (prep.transformPreview.histograms || {})[modelData] || []
                                            provenance: prep.transformPreview.pipeline || ""
                                            numericX: true; bars: true; exportAllowed: false
                                            caption: (modelData === "before" ? "Before · " : "After · ") + (prep.transformPreview.feature || "")
                                            xLabel: modelData === "before" ? "Original feature value" : "Transformed feature value"
                                            yLabel: "Training observations"
                                            sourceLabel: "Descriptive training-only preview"
                                            ink: window.textMain; accent: window.accent
                                            surface: window.surface; borderInk: window.panelBorder
                                        }
                                    }
                                }
                                CheckBox { id: showFeatureAudit; text: "Show individual feature audit"; checked: false }
                                Label { text:"Inspect per-feature eligibility and audit findings; this does not modify the pipeline."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Repeater {
                                    model:showFeatureAudit.checked ? (prep.audit.features||[]) : []
                                    delegate:Rectangle {
                                        required property var modelData
                                        Layout.fillWidth:true; implicitHeight:detail.implicitHeight+16; radius:8
                                        color:window.raised; border.color:modelData.status==="BLOCKED"?window.purple:window.panelBorder
                                        ColumnLayout { id:detail; anchors.fill:parent; anchors.margins:8
                                            Label { text:modelData.name+"  ·  "+modelData.kind+"  ·  "+modelData.status; textFormat:Text.PlainText; color:window.textMain; font.bold:true; Layout.fillWidth:true; wrapMode:Text.WrapAnywhere }
                                            Label { text:modelData.missing+" missing · "+modelData.distinct+" distinct · "+modelData.pipeline; textFormat:Text.PlainText; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                        }
                                    }
                                }
                                Repeater { model:prep.audit.blockers||[]; delegate:Label { required property string modelData; text:"Blocked: "+modelData; textFormat:Text.PlainText; color:window.purple; Layout.fillWidth:true; wrapMode:Text.Wrap } }
                                Repeater { model:prep.audit.warnings||[]; delegate:Label { required property string modelData; text:"Review: "+modelData; textFormat:Text.PlainText; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap } }
                                    }
                                }
                                Label { text:"2 · Inner validation protocol"; color:window.accent; font.bold:true; font.pixelSize:16 }
                                Label { text:"Choose a protocol, validate its folds, then explicitly register candidates. No outer holdout is unlocked by these steps."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                GridLayout {
                                    columns:workspaceScroll.width<1500?2:4; Layout.fillWidth:true; enabled:!prep.cvJob
                                    Label { text:"Problem"; color:window.textMuted }
                                    ProjectCombo { id:problem; objectName:"preprocessProblem"; model:["regression","classification"]; Layout.fillWidth:true; onActivated:prep.invalidate() }
                                    Label { text:"CV method"; color:window.textMuted }
                                    ProjectCombo { id:cvMethod; objectName:"preprocessMethod"; Layout.fillWidth:true; model:(prep.audit.cv_methods||[]).filter(function(m){return m!=="stratified" || problem.currentText==="classification"}); onActivated:prep.invalidate() }
                                    Label { text:"Folds"; color:window.textMuted }
                                    SpinBox { id:cvFolds; from:2; to:10; value:5; onValueModified:prep.invalidate() }
                                    Label { text:"Random seed"; color:window.textMuted; visible:cvMethod.currentText!=="walk_forward" }
                                    SpinBox { id:cvSeed; visible:cvMethod.currentText!=="walk_forward"; from:0; to:2147483647; value:42; editable:true; onValueModified:prep.invalidate() }
                                    Label { visible:cvMethod.currentText==="walk_forward"; text:"Temporal gap"; color:window.textMuted }
                                    SpinBox { id:cvGap; visible:cvMethod.currentText==="walk_forward"; from:0; to:1000; value:0; onValueModified:prep.invalidate() }
                                    Label { text:"Primary metric"; color:window.textMuted }
                                    ProjectCombo { id:primaryMetric; Layout.fillWidth:true; model:problem.currentText==="regression"?["rmse","mae","r2"]:["balanced_accuracy","accuracy","f1_macro","log_loss"]; onActivated:prep.invalidate() }
                                }
                                PremiumButton {
                                    objectName:"preprocessDraft"; text:"Validate and save CV draft"; highlighted:true; Layout.fillWidth:true
                                    enabled:!prep.cvJob && !!window.activeVault && (prep.audit.blockers||[]).length===0 && cvMethod.currentText!=="" && !analysisPoll.running && !actionLayout.batchRun.running
                                    onClicked: { prep.invalidate(); prep.draft=scientificBridge.preprocessingDraft(window.activeVault,problem.currentText,cvMethod.currentText,cvFolds.value,primaryMetric.model,cvSeed.value,cvMethod.currentText==="walk_forward"?cvGap.value:0,prep.policy()) }
                                }
                                Label { visible:!!prep.draft.status; text:prep.draft.status==="READY"?"Validated fold plan · no fit or approval":(prep.draft.message||prep.draft.status||""); Layout.fillWidth:true; wrapMode:Text.Wrap; color:prep.draft.status==="READY"?window.positive:window.purple }
                                Repeater {
                                    model:prep.draft.folds||[]
                                    delegate:RowLayout {
                                        required property var modelData
                                        Layout.fillWidth:true
                                        Label { text:"Fold "+modelData.fold; color:window.textMain; Layout.preferredWidth:60 }
                                        Rectangle {
                                            Layout.fillWidth:true; height:12; radius:6; color:window.purple
                                            Rectangle { width:parent.width*modelData.fit_rows/(modelData.fit_rows+modelData.validation_rows); height:parent.height; radius:6; color:window.positive }
                                        }
                                        Label { text:modelData.fit_rows+" fit / "+modelData.validation_rows+" inner val"; color:window.textMuted }
                                    }
                                }
                                Label { visible:prep.draft.status==="READY"; text:"3 · Freeze model candidates before inner CV"; color:window.accent; font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Label { visible:prep.draft.status==="READY"; text:"Registered candidates: "+prep.models.join(", ")+"  ·  Primary metric: "+primaryMetric.currentText; color:window.textMain; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                CheckBox { id:preregConfirm; objectName:"preregConfirm"; visible:prep.draft.status==="READY"; enabled:!prep.cvJob && prep.registration.status!=="COMPLETED"; text:"Confirm candidate set and primary metric (not gate approval)." }
                                PremiumButton {
                                    objectName:"preprocessRegister"; visible:prep.draft.status==="READY"; Layout.fillWidth:true
                                    text:"Preregister inner CV candidates"; highlighted:true; enabled:preregConfirm.checked && prep.registration.status!=="COMPLETED" && !prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running
                                    onClicked:prep.registration=scientificBridge.workbenchExecute("Artifact & Run Binding","sealed_cv_register",JSON.stringify({protocol:prep.draft.protocol,models:prep.models,primary_metric:primaryMetric.currentText}))
                                }
                                Label { visible:!!prep.registration.status; color:prep.registration.status==="COMPLETED"?window.positive:window.purple; text:prep.registration.status==="COMPLETED"?"Registration saved · G03 not approved · test remains blocked":(prep.registration.message||prep.registration.status||""); Layout.fillWidth:true; wrapMode:Text.Wrap }
                                TextField { visible:prep.registration.status==="COMPLETED"; text:prep.registration.result?prep.registration.result.registration:""; readOnly:true; selectByMouse:true; Layout.fillWidth:true; Accessible.name:"Registered CV artifact identity" }
                                PremiumButton {
                                    objectName:"preprocessRunCV"; visible:prep.registration.status==="COMPLETED"; Layout.fillWidth:true; highlighted:true
                                    enabled:!prep.cvJob && !analysisPoll.running && !actionLayout.batchRun.running && !prep.report.payload
                                    text:prep.cvJob?"Inner CV running…":"Run preregistered inner CV"
                                    onClicked: {
                                        prep.cvOutcome=scientificBridge.workbenchExecute("Ingestion & Validation Queue","sealed_cv_run_registered",JSON.stringify({registration:prep.registration.result.registration}))
                                        if(prep.cvOutcome.status==="COMPLETED") prep.cvJob=prep.cvOutcome.result.job
                                    }
                                }
                                Timer {
                                    interval:400; repeat:true; running:prep.cvJob!==""
                                    onTriggered: {
                                        var response=scientificBridge.analysisStatus(prep.cvJob)
                                        if(response.status!=="COMPLETED" || ["FAILED","CANCELLED"].indexOf(response.result.state)>=0) {
                                            prep.cvOutcome={status:"REJECTED",message:"Inner CV did not complete."}; prep.cvJob=""; return
                                        }
                                        if(response.result.state==="COMPLETED") {
                                            var completed=scientificBridge.workbenchExecute("Ingestion & Validation Queue","sealed_cv_collect",JSON.stringify({job:prep.cvJob}))
                                            prep.cvJob=""; prep.cvOutcome=completed
                                            if(completed.status==="COMPLETED") {
                                                var report=scientificBridge.workbenchExecute("Smart Advisor Health Checks","sealed_cv_registered_report",JSON.stringify({artifact:completed.result.artifact}))
                                                prep.report=report.status==="COMPLETED"?report.result:({})
                                                if(report.status!=="COMPLETED") prep.cvOutcome=report
                                            }
                                        }
                                    }
                                }
                                Label { visible:!!prep.cvOutcome.status; text:prep.cvJob?"Running fold-local fits…":prep.report.payload?"Inner CV aggregate results verified":(prep.cvOutcome.message||prep.cvOutcome.status||""); color:prep.report.payload?window.positive:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Repeater {
                                    model:prep.report.payload?prep.report.payload.scores:[]
                                    delegate:ColumnLayout {
                                        id: cvModelResult
                                        required property var modelData
                                        Layout.fillWidth:true
                                        Label { text:modelData.model; color:window.accent; font.bold:true }
                                        Repeater {
                                            model:Object.keys(cvModelResult.modelData.summary).map(function(m){return {metric:m,mean:cvModelResult.modelData.summary[m].mean,sd:cvModelResult.modelData.summary[m].sample_std}})
                                            delegate:Label { required property var modelData; text:modelData.metric+": "+Number(modelData.mean).toPrecision(5)+" ± "+Number(modelData.sd).toPrecision(4)+" (fold SD)"; color:window.textMain; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                        }
                                        Label {
                                            visible:!!cvModelResult.modelData.selection_counts
                                            text:"Feature selection audit · inner training folds"
                                            color:window.accent; font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap
                                        }
                                        Repeater {
                                            model:cvModelResult.modelData.selection_counts || []
                                            delegate:RowLayout {
                                                required property var modelData
                                                required property int index
                                                Layout.fillWidth:true
                                                Label { text:"Fold "+(index+1); color:window.textMain }
                                                ProgressBar { Layout.fillWidth:true; from:0; to:modelData.input_count; value:modelData.selected_count }
                                                Label { text:modelData.selected_count+" / "+modelData.input_count+" retained"; color:window.textMain }
                                            }
                                        }
                                        Label {
                                            visible:!!cvModelResult.modelData.selection_counts
                                            text:"Counts describe each fitted fold, not a final feature set."
                                            color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap
                                        }
                                    }
                                }
                                Label { visible:!!prep.report.payload; text:"Smart Advisor · descriptive matched-fold comparison vs dummy"; color:window.accent; font.bold:true; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                Repeater {
                                    model:prep.report.payload?prep.report.payload.advisor.comparisons:[]
                                    delegate:Label { required property var modelData; text:modelData.model+" · "+modelData.metric+": mean improvement "+Number(modelData.mean_improvement).toPrecision(4)+"; "+modelData.better_folds+"/"+modelData.folds+" better folds"; color:window.textMain; Layout.fillWidth:true; wrapMode:Text.Wrap }
                                }
                                Label { visible:!!prep.report.payload; text:"Descriptive results only — no champion, significance claim, G03 approval or holdout access."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }

                                PremiumButton { text:"Return to Data Analysis"; Layout.fillWidth:true; onClicked:appBridge.navigate("Data Analysis") }
                            }
                        }
                    }
                    Label { text: scientificBridge.trustedLocal ? "Trusted Local Research · verified train-only routes only; external holdouts remain sealed." : "scientific engine not connected: explicitly enable Trusted Local Research to allow train-only routes."; visible: window.activeModule === "Data Hub" || window.activeModule === "Data Analysis"; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    SurfaceCard {
                        visible: window.activeModule === "Overview"
                        Layout.fillWidth: true
                        Layout.preferredHeight: projectControls.implicitHeight + 24
                        ColumnLayout {
                            id: projectControls
                            anchors.fill: parent; anchors.margins: 12
                            spacing: 7
                            RowLayout {
                                Layout.fillWidth: true
                                Label { text: "PROJECT CENTER"; color: window.accent; font.bold: true; Layout.fillWidth: true }
                                Label { text: projectBridge.loaded ? "● LOCAL" : "○ CLOSED"; color: projectBridge.loaded ? window.positive : window.textMuted; font.pixelSize: 10 }
                            }
                            TextField {
                                id: projectName
                                objectName: "projectName"
                                Layout.fillWidth: true
                                placeholderText: "Project name"
                                maximumLength: 120
                                color: window.textMain
                                text: projectBridge.editName
                                readOnly: projectBridge.draftBlocked
                                onTextEdited: projectBridge.edit(text)
                                Accessible.name: "Project name"
                                background: Rectangle { radius: 8; color: window.raised; border.color: projectName.activeFocus ? window.accent : window.panelBorder }
                            }
                            GridLayout {
                                Layout.fillWidth: true
                                columns: width < 420 ? 2 : 4
                                PremiumButton { objectName: "projectCreate"; text: "Create"; Layout.fillWidth: true; enabled: !projectBridge.draftBlocked; onClicked: { if (projectBridge.create(projectName.text, appBridge.mode)) projectName.text = projectBridge.editName } }
                                PremiumButton { objectName: "projectSave"; text: "Save"; Layout.fillWidth: true; enabled: projectBridge.loaded && !projectBridge.draftBlocked; onClicked: { if (projectBridge.save(projectName.text, appBridge.mode)) projectName.text = projectBridge.editName } }
                                PremiumButton { objectName: "projectDiscard"; text: "Discard draft"; Layout.fillWidth: true; enabled: projectBridge.loaded && projectBridge.hasDraft; onClicked: { if (projectBridge.discardDraft()) projectName.text = projectBridge.editName } }
                                PremiumButton { text: "Close"; Layout.fillWidth: true; enabled: projectBridge.loaded; onClicked: { projectBridge.closeProject(); projectName.text = projectBridge.editName } }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                ProjectCombo { id: projectList; Layout.fillWidth: true; model: projectBridge.projects; textRole: "label"; valueRole: "project"; Accessible.name: "Saved projects" }
                                PremiumButton { text: "Open"; enabled: projectList.currentIndex >= 0; onClicked: { if (projectBridge.open(projectList.currentValue)) { projectName.text = projectBridge.editName; appBridge.selectMode(projectBridge.mode) } } }
                            }
                            RowLayout {
                                visible: projectBridge.loaded; Layout.fillWidth: true
                                ProjectCombo { id: revisionList; Layout.fillWidth: true; model: projectBridge.history; textRole: "label"; valueRole: "revision"; Accessible.name: "Project revision history" }
                                PremiumButton { text: "Restore"; enabled: revisionList.currentIndex >= 0 && !projectBridge.hasDraft; onClicked: { if (projectBridge.restore(revisionList.currentValue)) { projectName.text = projectBridge.editName; appBridge.selectMode(projectBridge.mode) } } }
                            }
                            Label { visible: projectBridge.loaded; text: "Revision " + projectBridge.revision.slice(0,12) + "  ·  " + projectBridge.history.length + " saved revisions"; color: window.purple; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            Label { visible:projectBridge.loaded && window.sealedVaultList.length>0; text:"Saving a project creates a new revision. Sealed evidence remains with the prior revision and is not transferred."; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                            Label { text: projectBridge.status; color: window.textMuted; Layout.fillWidth: true; wrapMode: Text.Wrap }
                        }
                    }
                    SurfaceCard {
                        visible: window.activeModule === "Settings & Diagnostics"
                        Layout.fillWidth: true
                        Layout.preferredHeight: recoveryControls.implicitHeight + 24
                        ColumnLayout {
                            id: recoveryControls
                            anchors.fill: parent; anchors.margins: 12; spacing: 8
                            Label { text: "CHECKPOINT & RECOVERY"; color: window.accent; font.bold: true }
                            Label { text: "Project metadata only · Scientific execution remains blocked"; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            PremiumButton { objectName: "checkpointExport"; text: "Export active project"; enabled: projectBridge.loaded; onClicked: projectBridge.exportCheckpoint() }
                            TextField { Layout.fillWidth: true; text: projectBridge.checkpointPath; readOnly: true; placeholderText: "Export path"; color: window.textMain; selectByMouse: true; Accessible.name: "Export path"; background: Rectangle { radius: 8; color: window.raised; border.color: window.panelBorder } }
                            TextField { Layout.fillWidth: true; text: projectBridge.checkpointDigest; readOnly: true; placeholderText: "Export SHA-256"; color: window.textMain; selectByMouse: true; Accessible.name: "Export SHA-256"; background: Rectangle { radius: 8; color: window.raised; border.color: window.panelBorder } }
                            TextField { id: restorePath; Layout.fillWidth: true; placeholderText: "Checkpoint file path"; color: window.textMain; Accessible.name: "Checkpoint file path"; background: Rectangle { radius: 8; color: window.raised; border.color: window.panelBorder } }
                            TextField { id: restoreDigest; Layout.fillWidth: true; placeholderText: "Independently retained SHA-256"; maximumLength: 64; color: window.textMain; Accessible.name: "Restore SHA-256"; background: Rectangle { radius: 8; color: window.raised; border.color: window.panelBorder } }
                            RowLayout {
                                PremiumButton { text: "Dry-run"; enabled: restorePath.text.length > 0 && restoreDigest.text.length === 64; onClicked: projectBridge.dryRunCheckpoint(restorePath.text, restoreDigest.text) }
                                PremiumButton { text: "Restore new"; enabled: restorePath.text.length > 0 && restoreDigest.text.length === 64; onClicked: projectBridge.restoreCheckpoint(restorePath.text, restoreDigest.text) }
                            }
                            Label { text: projectBridge.checkpointStatus; color: window.textMain; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            Label { text: "Unresolved journal operations: " + projectBridge.pendingCheckpoints; color: window.textMuted }
                            Label { text: "Remote source synchronization: not verified"; color: window.textMuted }
                        }
                    }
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
                                required property int index
                                property color cardHue: window.hues[index % window.hues.length]
                                border.color: cardHue
                                Layout.fillWidth: true
                                Layout.minimumWidth: 116
                                Layout.preferredHeight: 108
                                gradient: Gradient { GradientStop { position: 0; color: Qt.tint(window.raised, Qt.rgba(cardHue.r,cardHue.g,cardHue.b,0.22)) } GradientStop { position: 1; color: window.surface } }
                                ColumnLayout {
                                    anchors.fill: parent; anchors.margins: 12
                                    RowLayout { Layout.fillWidth: true; Label { text: modelData.name; color: cardHue; font.pixelSize: 12; font.weight: Font.DemiBold; Layout.fillWidth: true } Label { text: ["▤","◇","▥","☆"][index]; color: cardHue; font.pixelSize: 20 } }
                                    Label { text: modelData.value; color: window.textMain; font.bold: true; font.pixelSize: 26 }
                                    Label { text: modelData.detail; color: window.textMuted; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true }
                                }
                            }
                        }
                    }
                    SurfaceCard {
                        visible: window.activeModule === "Overview"
                        Layout.fillWidth: true
                        Layout.preferredHeight: (width < 574 ? 4 : 2) * 98 + 48
                        ColumnLayout {
                            id: gateLayout
                            anchors.fill: parent; anchors.margins: 12; spacing: 8
                            Label { text: "SCIENTIFIC VALIDATION PIPELINE  ·  G01–G07"; color: window.purple; font.bold: true; font.pixelSize: 12 }
                            GridLayout {
                                Layout.fillWidth: true
                                columns: width < 550 ? 2 : 4
                                id: gateGrid
                                columnSpacing: 20; rowSpacing: 28
                                Repeater {
                                    model: dashboardBridge.gates
                                    delegate: Rectangle {
                                        required property var modelData
                                        required property int index
                                        property color gateHue: window.hues[index % window.hues.length]
                                        Layout.fillWidth: true; Layout.preferredHeight: 70; Layout.minimumWidth: 90
                                        radius: 9; border.color: gateHue
                                        Canvas {
                                            anchors.top: parent.bottom; anchors.right: parent.right
                                            width: gateGrid.width; height: 28; z: 2
                                            visible: index < 6 && (index+1) % gateGrid.columns === 0
                                            onWidthChanged: requestPaint()
                                            onPaint: { var c=getContext("2d"); c.clearRect(0,0,width,height); c.strokeStyle=gateHue; c.lineWidth=1.5; c.beginPath(); c.moveTo(width-12,0); c.lineTo(width-12,13); c.lineTo(12,13); c.lineTo(12,27); c.moveTo(8,22); c.lineTo(12,27); c.lineTo(16,22); c.stroke() }
                                        }
                                        Canvas {
                                            anchors.left: parent.right; anchors.verticalCenter: parent.verticalCenter
                                            width: 20; height: 14; visible: index < 6 && (index+1) % (gateLayout.width < 550 ? 2 : 4) !== 0
                                            onPaint: { var c=getContext("2d"); c.clearRect(0,0,width,height); c.strokeStyle=gateHue; c.lineWidth=1.5; c.beginPath(); c.moveTo(1,7); c.lineTo(17,7); c.lineTo(12,3); c.moveTo(17,7); c.lineTo(12,11); c.stroke() }
                                        }
                                        gradient: Gradient { GradientStop { position: 0; color: Qt.tint(window.raised, Qt.rgba(gateHue.r,gateHue.g,gateHue.b,0.12)) } GradientStop { position: 1; color: window.surface } }
                                        ColumnLayout {
                                            anchors.fill: parent; anchors.margins: 7; spacing: 3
                                            Label { text: modelData.name; color: window.textMain; font.pixelSize: 11; font.bold: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                            RowLayout { Layout.fillWidth: true; Label { text: "○  " + modelData.status; color: window.textMuted; font.pixelSize: 10; Layout.fillWidth: true } Label { text: index < 6 ? "→ G0" + (index+2) : "END"; color: gateHue; font.pixelSize: 10 } }
                                        }
                                        ToolTip.visible: gateHover.hovered; ToolTip.text: projectBridge.workflow[index].detail
                                        HoverHandler { id: gateHover }
                                        TapHandler { enabled: projectBridge.workflow[index].navigable; onTapped: appBridge.navigate(projectBridge.workflow[index].module) }
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout {
                        visible: window.activeModule === "Overview"
                        Layout.fillWidth: true
                        spacing: 8
                        Label { text: "RESEARCH VISUALIZATIONS"; color: window.positive; font.bold: true; font.pixelSize: 12 }
                        Label { text: "No verified run metrics · visualizations do not invent data."; color: window.textMuted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            ScientificPlot {
                                Layout.fillWidth: true; Layout.preferredHeight: 172
                                ink: window.textMain; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                            }
                            ScientificDonut {
                                visible: !window.mobileLayout
                                Layout.fillWidth: true; Layout.preferredHeight: 172
                                ink: window.textMain; accent: window.purple; surface: window.surface; borderInk: window.panelBorder
                            }
                        }
                        ScientificDataTable {
                            Layout.fillWidth: true; Layout.preferredHeight: 180
                            ink: window.textMain; muted: window.textMuted; accent: window.accent; surface: window.surface; borderInk: window.panelBorder
                        }
                    }
                    SurfaceCard {
                        Layout.fillWidth: true
                        visible: window.activeModule === "Settings & Diagnostics"
                        Layout.preferredHeight: 240
                        ColumnLayout {
                            anchors.fill: parent; anchors.margins: 14
                            Label { text: "BACKGROUND JOB DIAGNOSTICS"; color: window.accent; font.bold: true; font.pixelSize: 12 }
                            Label { text: "Diagnostic only · Scientific execution blocked pending OS isolation"; color: window.textMuted; font.pixelSize: 11 }
                            RowLayout {
                                Layout.fillWidth: true
                                Label { text: jobBridge.status; color: window.textMain; Layout.preferredWidth: 90 }
                                ProgressBar { id: progress; Layout.fillWidth: true; from: 0; to: 100; value: jobBridge.progress; Accessible.name: "Diagnostic progress"; background: Rectangle { implicitHeight: 8; radius: 4; color: window.raised } contentItem: Item { implicitHeight: 8; Rectangle { width: progress.visualPosition * parent.width; height: parent.height; radius: 4; color: window.accent } } }
                                Label { text: jobBridge.progress + "%"; color: window.textMain }
                            }
                            Label { text: jobBridge.error; visible: text.length > 0; color: window.dark ? "#FF9CAA" : "#AD2E47"; wrapMode: Text.Wrap; Layout.fillWidth: true }
                            RowLayout {
                                Layout.fillWidth: true
                                PremiumButton { text: "Start diagnostic"; enabled: !jobBridge.busy; onClicked: jobBridge.start(); Accessible.name: "Start diagnostic" }
                                PremiumButton { text: "Cancel"; enabled: jobBridge.busy; onClicked: jobBridge.cancel(); Accessible.name: "Cancel diagnostic" }
                                Label { text: jobBridge.runId; Layout.fillWidth: true; elide: Text.ElideRight; color: window.textMuted; font.pixelSize: 10 }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                PremiumButton { text: "Export audit"; enabled: !jobBridge.busy && jobBridge.runId.length > 0; onClicked: jobBridge.exportAudit(); Accessible.name: "Export diagnostic audit" }
                                Label { text: jobBridge.auditPath; Layout.fillWidth: true; elide: Text.ElideMiddle; color: window.textMuted; ToolTip.visible: auditHover.hovered && text.length > 0; ToolTip.text: text; HoverHandler { id: auditHover } }
                            }
                            Label { text: jobBridge.auditMessage; visible: text.length > 0; Layout.fillWidth: true; wrapMode: Text.WrapAnywhere; color: window.textMuted; font.pixelSize: 10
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
            Layout.preferredWidth: 218
            Layout.fillHeight: true
            radius: 14; color: window.dark ? "#E6121D36" : "#F0F4F1FF"; border.color: window.panelBorder
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 14
                Label { text: "✧  SMART ADVISOR"; color: window.purple; font.bold: true; font.pixelSize: 12 }
                Label {
                    objectName:"advisorScope"
                    color:window.textMuted; wrapMode:Text.Wrap; Layout.fillWidth:true
                    text: !projectBridge.loaded ? "Create or open a research project." : !scientificBridge.trustedLocal ? "Scientific execution is blocked. Trusted Local Research is an explicit opt-in; OS isolation is not qualified." : !window.activeVault ? "No verified recommendations. Select and seal a dataset before exploring scientific results." : "Verified train-only context. Advice is descriptive; no gate approvals or automatic changes."
                }
                Rectangle {
                    Layout.fillWidth:true; Layout.preferredHeight:70; radius:10; border.color:window.purple
                    gradient:Gradient { GradientStop { position:0; color:Qt.tint(window.raised,"#337D69D9") } GradientStop { position:1; color:window.surface } }
                    ColumnLayout { anchors.fill:parent; anchors.margins:9
                        Label { text:"RESEARCH SCOPE"; color:window.purple; font.bold:true; font.pixelSize:11 }
                        Label { text:window.activeVault?"Train-only · holdouts locked":"No active sealed dataset"; color:window.textMain; Layout.fillWidth:true; wrapMode:Text.Wrap }
                    }
                }
                ScrollView {
                    Layout.fillWidth:true; Layout.fillHeight:true; contentWidth:availableWidth; clip:true
                    ColumnLayout {
                        width:parent.width; spacing:7
                        Label { text:"NEXT ACTION"; color:window.purple; font.bold:true; font.pixelSize:10 }
                        Label { color:window.textMain; Layout.fillWidth:true; wrapMode:Text.Wrap; text:!projectBridge.loaded?"Create a project in Data Hub.":!window.activeVault?"Assign roles, select distinct custodian keys, then seal.":window.activeModule==="Data Analysis"?"Review the result and its method assumptions before choosing a preprocessing protocol.":window.activeModule==="Preprocessing"?(prep.report.payload?"Review matched-fold results. Candidate selection and gate approval are separate decisions.":prep.registration.status==="COMPLETED"?"Run the preregistered inner CV when ready.":"Review missingness, feature types and CV design."):"Open Data Analysis or Preprocessing." }
                        Repeater {
                            model:window.activeVault && window.activeModule==="Data Analysis" ? (actionLayout.scientificView.advisor_details||[]) : []
                            delegate:Label { required property var modelData; text:typeof modelData==="string"?modelData:JSON.stringify(modelData); textFormat:Text.PlainText; color:window.textMuted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                        }
                        Repeater {
                            model:window.activeVault && window.activeModule==="Preprocessing" ? (window.activeAudit.blockers||[]).concat(window.activeAudit.warnings||[]) : []
                            delegate:Label { required property string modelData; text:modelData; textFormat:Text.PlainText; color:window.purple; Layout.fillWidth:true; wrapMode:Text.Wrap }
                        }
                        PremiumButton { visible:window.activeModule!=="Data Hub" && !window.activeVault; text:"Open Data Hub"; Layout.fillWidth:true; onClicked:appBridge.navigate("Data Hub") }
                        PremiumButton { visible:window.activeModule==="Data Analysis" && !!window.activeVault; text:"Open Preprocessing"; Layout.fillWidth:true; onClicked:appBridge.navigate("Preprocessing") }
                    }
                }
                PremiumButton { text: "Hide advisor"; onClicked: window.advisorEnabled = false; Layout.fillWidth: true }
            }
        }
    }
    footer: ToolBar {
        height: 44
        background: Rectangle { color: window.dark ? "#E6121D36" : "#F0F4F1FF"; border.color: window.panelBorder }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14
            Label { text: (projectBridge.loaded ? projectBridge.name : "No project loaded") + (window.activeVault ? "  ·  " + window.activeVault.slice(0,12) + " · " + window.activeAudit.train_rows + " train / " + window.activeAudit.validation_rows + " validation / " + window.activeAudit.test_rows + " test locked" + (prep.cvJob?" · CV running":prep.report.payload?" · inner CV reviewed":analysisPoll.running?" · analysis running":actionLayout.scientificView.method?" · result verified":"") : (guided.info.status === "READY" ? " · " + guided.info.rows + " rows · " + guided.info.columns.length + " columns · Not sealed" : " · No active sealed dataset")); Layout.fillWidth: true; elide: Text.ElideRight; color: window.textMuted; font.pixelSize: 11 }
            PremiumButton { text: "Advisor"; visible: !window.compact && !window.advisorEnabled; onClicked: window.advisorEnabled = true }
            LiveTrace { visible: !window.compact; Layout.preferredWidth: 68; Layout.preferredHeight: 26; samples: resourceTelemetry.cpuHistory }
            LiveTrace { visible: !window.compact; Layout.preferredWidth: 68; Layout.preferredHeight: 26; samples: resourceTelemetry.ramHistory; ink: window.purple }
            Repeater { model: ["CPU " + resourceTelemetry.cpu, "RAM " + resourceTelemetry.ram, "GPU " + resourceTelemetry.gpu]; delegate: Rectangle { required property string modelData; Layout.preferredWidth: metric.implicitWidth + 16; Layout.preferredHeight: 26; radius: 8; color: window.raised; border.color: window.panelBorder; Label { id: metric; anchors.centerIn: parent; text: modelData; color: window.textMain; font.pixelSize: 11 } } }
        }
    }
    Shortcut { sequence: "Ctrl+K"; onActivated: { if (moduleSearch.visible) moduleSearch.forceActiveFocus() } }
    Shortcut { sequence: "Ctrl+1"; onActivated: window.dark = !window.dark }

    Shortcut { sequence: "Escape"; onActivated: { if (window.visibility === Window.FullScreen) window.visibility = Window.Windowed } }
}
