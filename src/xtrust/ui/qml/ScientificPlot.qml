import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

Rectangle {
    id: plot
    property var points: []
    property var categoryLabels: []
    property bool numericX: false
    property bool scatter: false
    property bool bars: false
    property string xLabel: ""
    property string yLabel: ""
    property bool exportAllowed: true
    property string sourceLabel: "Verified source"
    property string provenance: ""
    property string caption: "Model performance"
    property color ink: "#14263E"
    property color accent: "#076E95"
    property color surface: "#FFFFFF"
    property color borderInk: "#B3C5D8"
    property real zoom: 1.0
    property real panX: 0
    property real panY: 0
    property int hoverIndex: -1
    property bool allowFullscreen: true
    property real dragStartX: 0
    property real dragStartY: 0
    property real panStartX: 0
    property real panStartY: 0
    readonly property bool verified: provenance.length > 0 && points.length >= 1
    onZoomChanged: { if (zoom === 1) { panX = 0; panY = 0 } }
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
            Button { text: "Reset"; enabled: plot.verified; onClicked: { plot.zoom = 1; plot.panX = 0; plot.panY = 0 } }
            Button { text: "PNG"; enabled: plot.verified && plot.exportAllowed; onClicked: exportDialog.open() }
            Button {
                text: "Full screen"; enabled: plot.verified && plot.allowFullscreen
                Accessible.name: "Full screen scientific plot"
                onClicked: fullPreview.open()
            }
            Label { id: exportStatus; color: plot.ink; font.pixelSize: 10; Layout.fillWidth: true }
        }
        Label { text: plot.yLabel; visible: text.length > 0; color: plot.ink }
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
                    if (plot.bars) min = Math.min(0,min)
                    if (max === min) { max = min + 1; min = min - 1 }
                    if (xmin === xmax) { xmin -= 1; xmax += 1 }
                    else if (plot.bars) { var pad=(xmax-xmin)/Math.max(1,plot.points.length-1)/2; xmin-=pad; xmax+=pad }
                    var baseline = min + (max - min) / 2
                    var range = (max - min) / plot.zoom
                    min = baseline - range / 2; max = baseline + range / 2
                    var left=78, top=12, pw=width-left-24, ph=height-top-30
                    if (pw<20 || ph<20) return
                    function fmt(v) { return Number(v.toPrecision(4)).toString() }
                    ctx.font = "11px sans-serif"; ctx.fillStyle=plot.ink
                    ctx.strokeStyle=plot.borderInk; ctx.lineWidth=1
                    for (var t=0;t<=4;t++) {
                        var yy=top+ph*t/4, xx=left+pw*t/4
                        ctx.globalAlpha=.35; ctx.beginPath(); ctx.moveTo(left,yy); ctx.lineTo(left+pw,yy); ctx.moveTo(xx,top); ctx.lineTo(xx,top+ph); ctx.stroke(); ctx.globalAlpha=1
                        ctx.textAlign="right"; ctx.fillText(fmt(max-(max-min)*t/4),left-6,yy+4)
                        if (!plot.categoryLabels.length) { ctx.textAlign="center"; ctx.fillText(fmt(xmin+(xmax-xmin)*t/4),xx,top+ph+17) }
                    }
                    ctx.beginPath(); ctx.moveTo(left,top); ctx.lineTo(left,top+ph); ctx.lineTo(left+pw,top+ph); ctx.stroke()
                    ctx.save(); ctx.beginPath(); ctx.rect(left,top,pw,ph); ctx.clip()
                    ctx.strokeStyle = plot.accent; ctx.lineWidth = 2
                    ctx.beginPath()
                    for (var j = 0; j < plot.points.length; ++j) {
                        var val = Number(plot.points[j].y)
                        var xv = plot.numericX ? Number(plot.points[j].x) : j
                        var px = left + (xv-xmin)/(xmax-xmin) * pw + plot.panX
                        var py = top + (1 - (val-min)/(max-min)) * ph + plot.panY
                        if (plot.bars) { var bw=pw/Math.max(1,plot.points.length)*0.85; var zero=top+(1-(0-min)/(max-min))*ph+plot.panY; ctx.fillStyle=plot.accent; ctx.fillRect(px-bw/2,Math.min(py,zero),bw,Math.abs(zero-py)) }
                        else if (plot.scatter) { ctx.moveTo(px+2,py); ctx.arc(px,py,2,0,2*Math.PI) }
                        else if (j === 0) ctx.moveTo(px,py); else ctx.lineTo(px,py)
                    }
                    if (!plot.bars) { if (plot.scatter) ctx.fill(); else ctx.stroke() }
                    if (plot.hoverIndex >= 0 && plot.hoverIndex < plot.points.length) {
                        var h = plot.points[plot.hoverIndex]
                        var hx = plot.numericX ? Number(h.x) : plot.hoverIndex
                        var hpX = left + (hx-xmin)/(xmax-xmin) * pw + plot.panX
                        var hpY = top + (1 - (Number(h.y)-min)/(max-min)) * ph + plot.panY
                        ctx.beginPath(); ctx.arc(hpX, hpY, 5, 0, 2*Math.PI); ctx.stroke()
                    }
                    ctx.restore()
                    if (plot.categoryLabels.length === plot.points.length) {
                        ctx.fillStyle=plot.ink; ctx.textAlign="center"
                        var stride=Math.max(1,Math.ceil(plot.points.length*65/pw))
                        for (var k=0;k<plot.points.length;k+=stride) {
                            var cx=left+(Number(plot.points[k].x)-xmin)/(xmax-xmin)*pw+plot.panX
                            if (cx>=left && cx<=left+pw) ctx.fillText(String(plot.categoryLabels[k]).slice(0,12),cx,top+ph+17)
                        }
                    }
                }
                Connections {
                    target: plot
                    function onInkChanged() { canvas.requestPaint() }
                    function onBorderInkChanged() { canvas.requestPaint() }
                    function onAccentChanged() { canvas.requestPaint() }
                    function onCategoryLabelsChanged() { canvas.requestPaint() }
                    function onPointsChanged() { canvas.requestPaint() }
                    function onProvenanceChanged() { canvas.requestPaint() }
                    function onZoomChanged() { canvas.requestPaint() }
                    function onNumericXChanged() { canvas.requestPaint() }
                    function onBarsChanged() { canvas.requestPaint() }
                    function onScatterChanged() { canvas.requestPaint() }
                    function onPanXChanged() { canvas.requestPaint() }
                    function onPanYChanged() { canvas.requestPaint() }
                    function onHoverIndexChanged() { canvas.requestPaint() }
                }
            }
            MouseArea {
                anchors.fill: canvas
                enabled: plot.verified
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton
                cursorShape: pressed ? Qt.ClosedHandCursor : Qt.CrossCursor
                onPressed: function(mouse) {
                    plot.dragStartX=mouse.x; plot.dragStartY=mouse.y
                    plot.panStartX=plot.panX; plot.panStartY=plot.panY
                }
                onPositionChanged: function(mouse) {
                    if (pressed) {
                        plot.panX=plot.panStartX + mouse.x - plot.dragStartX
                        plot.panY=plot.panStartY + mouse.y - plot.dragStartY
                        return
                    }
                    var best = -1, gap = Infinity
                    var xs = plot.points.map(function(p,i){return plot.numericX ? Number(p.x) : i})
                    var xmin = Math.min.apply(null,xs), xmax = Math.max.apply(null,xs)
                    if (plot.bars && xmax!==xmin) { var pad=(xmax-xmin)/Math.max(1,xs.length-1)/2; xmin-=pad; xmax+=pad }
                    for(var i=0;i<xs.length;i++) {
                        var pixel = 78 + (xmax===xmin ? .5 : (xs[i]-xmin)/(xmax-xmin))*(canvas.width-102)+plot.panX
                        var d = Math.abs(pixel-mouse.x)
                        if(d<gap){gap=d;best=i}
                    }
                    plot.hoverIndex = gap < 22 ? best : -1
                }
                onExited: plot.hoverIndex = -1
                onWheel: function(wheel) {
                    plot.zoom = Math.max(1, Math.min(8, plot.zoom*(wheel.angleDelta.y>0?1.15:1/1.15)))
                    wheel.accepted = true
                }
            }
        }
        Label {
            visible: plot.verified && plot.hoverIndex >= 0
            text: plot.hoverIndex >= 0 && plot.hoverIndex < plot.points.length ? (plot.categoryLabels[plot.hoverIndex] || ("Point " + (plot.hoverIndex+1))) + " · x=" + Number(plot.points[plot.hoverIndex].x).toPrecision(5)
                  + " · y=" + Number(plot.points[plot.hoverIndex].y).toPrecision(5) : ""
            color: plot.ink
            font.pixelSize: 11
        }
        Label {
            visible: plot.verified
            text: (plot.xLabel ? plot.xLabel + " · " : "") + plot.sourceLabel + ": " + plot.provenance.slice(0, 16) + "…"
            color: plot.ink
            font.pixelSize: 10
            Accessible.name: "Scientific plot provenance"
        }
    }

    Popup {
        id: fullPreview
        modal: true
        focus: true
        parent: Overlay.overlay
        width: Math.max(400, Overlay.overlay.width-80)
        height: Math.max(300, Overlay.overlay.height-80)
        anchors.centerIn: Overlay.overlay
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        background: Rectangle { color: plot.surface; border.color: plot.borderInk; radius: 12 }
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 12
            Label { text: plot.caption + " · verified train-only snapshot"; color: plot.ink; font.bold: true }
            Loader {
                id: fullscreenGraph
                active: fullPreview.visible
                source: "ScientificPlot.qml"
                Layout.fillWidth: true
                Layout.fillHeight: true
                onLoaded: {
                    item.points = plot.points
                    item.categoryLabels = plot.categoryLabels
                    item.numericX = plot.numericX
                    item.scatter = plot.scatter
                    item.bars = plot.bars
                    item.xLabel = plot.xLabel
                    item.yLabel = plot.yLabel
                    item.exportAllowed = false
                    item.sourceLabel = plot.sourceLabel
                    item.provenance = plot.provenance
                    item.caption = plot.caption
                    item.ink = plot.ink
                    item.accent = plot.accent
                    item.surface = plot.surface
                    item.borderInk = plot.borderInk
                    item.allowFullscreen = false
                }
            }
            Button { text: "Close"; onClicked: fullPreview.close() }
        }
    }
}
