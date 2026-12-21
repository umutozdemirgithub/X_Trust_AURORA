import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

Rectangle {
    id: plot
    property var points: []
    property bool numericX: false
    property bool scatter: false
    property bool exportAllowed: true
    property string sourceLabel: "Verified source"
    property string provenance: ""
    property string caption: "Model performance"
    property color ink: "#14263E"
    property color accent: "#076E95"
    property color surface: "#FFFFFF"
    property color borderInk: "#B3C5D8"
    property real zoom: 1.0
    readonly property bool verified: provenance.length > 0 && points.length >= 2
    signal plotPointSelected(int pointIndex)
    color: surface
    border.color: borderInk
    radius: 12
    implicitHeight: 190
    implicitWidth: 250

    FileDialog {
        id: exportDialog
        title: "Export scientific plot PNG"
        fileMode: FileDialog.SaveFile
        nameFilters: ["PNG images (*.png)"]
        defaultSuffix: "png"
        onAccepted: {
            if (!plot.verified) return
            if (!plot.exportAllowed) return
            var target = selectedFile.toString()
            if (target.indexOf("file:///") !== 0) return
            target = decodeURIComponent(target.slice(Qt.platform.os === "windows" ? 8 : 7))
            plot.grabToImage(function(result) { exportStatus.text = result.saveToFile(target) ? "PNG saved" : "PNG export failed" })
        }
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 5
        RowLayout {
            Layout.fillWidth: true
            Label { text: plot.caption; color: plot.ink; font.bold: true; Layout.fillWidth: true; elide: Text.ElideRight }
            Button {
                text: "−"; implicitWidth: 34; implicitHeight: 30; enabled: plot.verified && plot.zoom > 1; Accessible.name: "Zoom out"
                onClicked: plot.zoom = Math.max(1, plot.zoom / 1.2)
            }
            Button {
                text: "+"; implicitWidth: 34; implicitHeight: 30; enabled: plot.verified && plot.zoom < 4; Accessible.name: "Zoom in"
                onClicked: plot.zoom = Math.min(4, plot.zoom * 1.2)
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Button { text: "Reset"; enabled: plot.verified; onClicked: plot.zoom = 1 }
            Button { text: "PNG"; enabled: plot.verified && plot.exportAllowed; onClicked: exportDialog.open() }
            Label { id: exportStatus; color: plot.ink; font.pixelSize: 10; Layout.fillWidth: true }
        }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Label {
                anchors.centerIn: parent
                visible: !plot.verified
                text: "No verified scientific series"
                color: plot.ink
                opacity: 0.8
                wrapMode: Text.Wrap
                horizontalAlignment: Text.AlignHCenter
            }
            Canvas {
                id: canvas
                anchors.fill: parent
                visible: plot.verified
                onPaint: {
                    var ctx = getContext("2d"); ctx.clearRect(0, 0, width, height)
                    if (!plot.verified || width < 30 || height < 30) return
                    var min = Infinity, max = -Infinity, xmin = Infinity, xmax = -Infinity
                    for (var i = 0; i < plot.points.length; ++i) {
                        var y = Number(plot.points[i].y)
                        if (!isFinite(y)) return
                        min = Math.min(y, min); max = Math.max(y, max)
                        var x = plot.numericX ? Number(plot.points[i].x) : i
                        if (!isFinite(x)) return
                        xmin = Math.min(xmin, x); xmax = Math.max(xmax, x)
                    }
                    if (max === min) { max = min + 1; min = min - 1 }
                    var baseline = min + (max - min) / 2
                    var range = (max - min) / plot.zoom
                    min = baseline - range / 2; max = baseline + range / 2
                    ctx.strokeStyle = plot.borderInk; ctx.lineWidth = 1
                    ctx.beginPath(); ctx.moveTo(14, 7); ctx.lineTo(14, height-16)
                    ctx.lineTo(width-8, height-16); ctx.stroke()
                    ctx.strokeStyle = plot.accent; ctx.lineWidth = 2
                    ctx.beginPath()
                    for (var j = 0; j < plot.points.length; ++j) {
                        var val = Number(plot.points[j].y)
                        var xv = plot.numericX ? Number(plot.points[j].x) : j
                        var px = 14 + (xmax === xmin ? 0.5 : (xv-xmin)/(xmax-xmin)) * (width-24)
                        var py = 7 + (1 - (val-min)/(max-min)) * (height-23)
                        if (plot.scatter) { ctx.moveTo(px+2,py); ctx.arc(px,py,2,0,2*Math.PI) }
                        else if (j === 0) ctx.moveTo(px,py); else ctx.lineTo(px,py)
                    }
                    ctx.stroke()
                }
                Connections {
                    target: plot
                    function onPointsChanged() { canvas.requestPaint() }
                    function onProvenanceChanged() { canvas.requestPaint() }
                    function onZoomChanged() { canvas.requestPaint() }
                    function onNumericXChanged() { canvas.requestPaint() }
                    function onScatterChanged() { canvas.requestPaint() }
                }
            }
        }
        Label {
            visible: plot.verified
            text: plot.sourceLabel + ": " + plot.provenance.slice(0, 16) + "…"
            color: plot.ink
            font.pixelSize: 10
            Accessible.name: "Scientific plot provenance"
        }
    }
}
