import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: table
    property var rows: []
    property var columns: []
    property string provenance: ""
    property color ink: "#14263E"
    property color muted: "#455D76"
    property color accent: "#076E95"
    property color surface: "#FFFFFF"
    property color borderInk: "#B3C5D8"
    property string filterText: ""
    property string sortBy: ""
    property bool ascending: true
    readonly property bool verified: provenance.length > 0 && rows.length > 0 && columns.length > 0
    property var visibleRows: {
        var text = filterText.toLowerCase()
        var result = rows.filter(function(row) {
            if (text.length === 0) return true
            return columns.some(function(key) { return String(row[key] === undefined ? "" : row[key]).toLowerCase().indexOf(text) >= 0 })
        })
        if (sortBy.length > 0) result.sort(function(a, b) {
            var va = String(a[sortBy] === undefined ? "" : a[sortBy])
            var vb = String(b[sortBy] === undefined ? "" : b[sortBy])
            var na = Number(va), nb = Number(vb)
            var comparison = isFinite(na) && isFinite(nb) && va.length > 0 && vb.length > 0 ? na - nb : va.localeCompare(vb)
            return ascending ? comparison : -comparison
        })
        return result
    }
    color: surface
    border.color: borderInk
    radius: 12
    implicitHeight: 240
    implicitWidth: 280

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 6
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Research data table"; color: table.ink; font.bold: true; Layout.fillWidth: true }
            TextField {
                enabled: table.verified
                Layout.preferredWidth: Math.min(180, Math.max(85, table.width * 0.26))
                placeholderText: "Filter verified rows"
                color: table.ink
                placeholderTextColor: table.muted
                text: table.filterText
                onTextEdited: table.filterText = text
                Accessible.name: "Search research table"
            }
        }
        Label {
            visible: !table.verified
            Layout.fillWidth: true
            Layout.fillHeight: true
            text: "No validated dataset or provenance available"
            color: table.muted
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            wrapMode: Text.Wrap
        }
        ScrollView {
            visible: table.verified
            Layout.fillHeight: true
            Layout.fillWidth: true
            clip: true
            contentWidth: Math.max(availableWidth, table.columns.length * 140)
            ColumnLayout {
                width: parent.width
                spacing: 0
                Row {
                    height: 33
                    Repeater {
                        model: table.columns
                        delegate: Button {
                            required property string modelData
                            width: 140; height: 33
                            text: modelData + (table.sortBy === modelData ? (table.ascending ? " ▲" : " ▼") : "")
                            onClicked: {
                                if (table.sortBy === modelData) table.ascending = !table.ascending
                                else { table.sortBy = modelData; table.ascending = true }
                            }
                            Accessible.name: "Sort column " + modelData
                        }
                    }
                }
                ListView {
                    width: parent.width
                    height: Math.max(70, table.height - 104)
                    clip: true
                    model: table.visibleRows
                    delegate: Rectangle {
                        id: dataRow
                        required property var modelData
                        required property int index
                        width: table.columns.length * 140
                        height: 30
                        color: index % 2 === 0 ? table.surface : Qt.tint(table.surface, "#11076E95")
                        Row {
                            Repeater {
                                model: table.columns
                                delegate: Label {
                                    required property string modelData
                                    width: 140; height: 30
                                    text: String(dataRow.modelData[modelData] === undefined ? "" : dataRow.modelData[modelData])
                                    color: table.ink
                                    verticalAlignment: Text.AlignVCenter
                                    elide: Text.ElideRight
                                    leftPadding: 7
                                }
                            }
                        }
                    }
                }
            }
        }
        Label {
            visible: table.verified
            text: table.visibleRows.length + " / " + table.rows.length + " rows  ·  source " + table.provenance.slice(0, 12)
            color: table.muted
            font.pixelSize: 10
        }
    }
}
