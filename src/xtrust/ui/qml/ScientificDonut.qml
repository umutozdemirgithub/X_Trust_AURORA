import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: donut
    property var slices: []
    property string provenance: ""
    property color ink: "#14263E"
    property color accent: "#076E95"
    property color surface: "#FFFFFF"
    property color borderInk: "#B3C5D8"
    readonly property bool verified: provenance.length > 0 && slices.length > 0
    color: surface
    border.color: borderInk
    radius: 12
    implicitWidth: 230
    implicitHeight: 190
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 10
        Label { text: "Distribution"; color: donut.ink; font.bold: true }
        Item {
            Layout.fillWidth: true; Layout.fillHeight: true
            Label { visible: !donut.verified; anchors.centerIn: parent; text: "No verified distribution"; color: donut.ink; wrapMode: Text.Wrap }
            Canvas {
                id: canvas
                visible: donut.verified
                anchors.fill: parent
                onPaint: {
                    var c=getContext("2d"); c.clearRect(0,0,width,height)
                    if (!donut.verified) return
                    var total=0
                    for(var i=0;i<donut.slices.length;++i){
                        var value=Number(donut.slices[i].value)
                        if(!isFinite(value) || value < 0) return
                        total+=value
                    }
                    if(total <= 0) return
                    var colors=[donut.accent, "#A68AE3", "#50B6A7", "#EDB45B", "#D0799F"]
                    var angle=-Math.PI/2
                    var r=Math.min(width,height)*0.42
                    for(var j=0;j<donut.slices.length;++j){
                        var portion=Number(donut.slices[j].value)/total * Math.PI*2
                        c.beginPath(); c.arc(width/2,height/2,r,angle,angle+portion)
                        c.strokeStyle=colors[j%colors.length]; c.lineWidth=Math.max(8,r*0.38); c.stroke()
                        angle+=portion
                    }
                }
                Connections {
                    target: donut
                    function onSlicesChanged() { canvas.requestPaint() }
                    function onProvenanceChanged() { canvas.requestPaint() }
                }
            }
        }
    }
}
