import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

GroupBox {
    id: studio
    objectName: "researchStudio"
    title: "Scientific Research Studio · V3-A"
    property var bridge
    property var project
    property string vault: ""
    property var schema: []
    property color ink: palette.text
    property color muted: palette.text
    property color accent: palette.highlight
    property color raised: palette.base
    property color borderInk: palette.mid
    property var resultPayload: outcome.output ? outcome.output.receipt.payload : (outcome.payload || ({}))
    property var resultData: resultPayload.result || ({})
    property var metrics: {
        var r=resultData
        if(typeof r==="number") return [{key:"Power",value:r.toPrecision(7)}]
        return Object.keys(r).filter(function(k){return typeof r[k]==="number" || typeof r[k]==="boolean" || (Array.isArray(r[k]) && r[k].length===2 && r[k].every(function(v){return typeof v==="number"}))})
            .map(function(k){return {key:k.replace(/_/g," "),value:Array.isArray(r[k])?r[k].map(function(v){return v.toPrecision(6)}).join(" – "):typeof r[k]==="number"?r[k].toPrecision(7):String(r[k])}})
    }
    property var series: {
        var r=resultData, xs=[],ys=[],label="",xLabel="",yLabel=""
        if(Array.isArray(r.forecast)){ys=r.forecast;xs=ys.map(function(_,i){return i+1});label="Conditional forecast (point estimates)";xLabel="Forecast step";yLabel="Prediction"}
        else if(Array.isArray(r.autocorrelation)){ys=r.autocorrelation;xs=r.lags;label="Sample autocorrelation";xLabel="Lag";yLabel="ACF"}
        else if(Array.isArray(r.welch_psd)){ys=r.welch_psd;xs=r.welch_frequency_hz;label="Welch power spectral density";xLabel="Frequency (Hz)";yLabel="PSD"}
        if(!Array.isArray(xs) || xs.length!==ys.length) return ({points:[]})
        var stride=Math.max(1,Math.ceil(ys.length/1000)),points=[]
        for(var i=0;i<ys.length;i+=stride) if(typeof xs[i]==="number" && typeof ys[i]==="number") points.push({x:xs[i],y:ys[i]})
        return {points:points,label:label+(stride>1?" · sampled preview":""),xLabel:xLabel,yLabel:yLabel}
    }
    property var catalog: bridge ? bridge.researchCatalog() : []
    property var families: {
        var names=[]
        catalog.forEach(function(r){if(names.indexOf(r.family)<0) names.push(r.family)})
        return names
    }
    property var methods: catalog.filter(function(r){return r.family===family.currentText})
    property var selected: methods[method.currentIndex] || ({})
    property var fields: selected.method ? bridge.researchFields(selected.method,schema) : ({})
    property string job: ""
    property var outcome: ({})
    property string notice: ""
    property var history: []
    property bool busy: job !== ""
    property bool trusted: bridge && bridge.trustedLocal
    function clearContext() {
        if(job && trusted) bridge.researchCancel(job)
        job=""; outcome=({}); notice=""; refreshHistory()
    }
    function refreshHistory() {
        history=trusted && vault ? bridge.researchHistory(vault) : []
    }
    onVaultChanged: clearContext()
    onTrustedChanged: clearContext()
    onSelectedChanged: if(!busy) { outcome=({}); notice="" }
    Connections {
        target: studio.project
        function onChanged() { studio.clearContext() }
    }
    function submit() {
        var bindings={}, parameters={}
        try {
            for(var i=0;i<bindingRepeater.count;i++) {
                var b=bindingRepeater.itemAt(i)
                var value=b.selection()
                if(!value || (Array.isArray(value) && !value.length)) throw Error("Select columns for "+b.modelData.name)
                bindings[b.modelData.name]=value
            }
            for(var j=0;j<parameterRepeater.count;j++) {
                var p=parameterRepeater.itemAt(j)
                var value=p.entered.trim()
                if(value==="") {
                    if(p.modelData.required) throw Error("Enter "+p.modelData.name)
                    continue
                }
                parameters[p.modelData.name]=JSON.parse(value)
            }
        } catch(e) { notice=String(e); return }
        notice=""; outcome=({})
        if(selected.route==="design") {
            outcome=bridge.researchDesign(selected.method,parameters)
            notice=outcome.status==="READY" ? "Prospective design result · no dataset used" : outcome.message
            return
        }
        var r=bridge.researchSubmit(vault,selected.method,bindings,parameters)
        if(r.status==="READY") { job=r.job; notice="Queued · training capsule only" }
        else notice=r.message || r.status
    }
    Timer {
        interval:450; repeat:true; running:studio.busy
        onTriggered: {
            var r=studio.bridge.researchStatus(studio.job)
            if(r.status!=="READY") { studio.notice=r.message || r.status;studio.job="";return }
            studio.notice=r.state+" · "+(r.progress || 0)+"%"
            if(["COMPLETED","FAILED","CANCELLED"].indexOf(r.state)>=0) {
                studio.outcome=r;studio.job="";studio.refreshHistory()
            }
        }
    }
    FileDialog {
        id: exportDialog
        title:"Export verified research receipt"
        fileMode:FileDialog.SaveFile
        nameFilters:["JSON (*.json)"];defaultSuffix:"json"
        onAccepted:studio.notice=studio.bridge.researchExport(selectedFile,studio.outcome.artifact) ? "Receipt exported" : "Export rejected (verify scope and select a new file)"
    }
    ColumnLayout {
        anchors.fill:parent
        spacing:10
        Label {
            Layout.fillWidth:true; wrapMode:Text.Wrap; color:studio.muted
            text:"Exploratory, train-only analysis. Trusted Local Research is not verified OS isolation; confirmatory inference and holdout access remain blocked."
        }
        ComboBox {
            id:family;objectName:"researchFamily";Layout.fillWidth:true
            model:studio.families;enabled:!studio.busy
            Accessible.name:"Scientific method family"
        }
        ComboBox {
            id:method;objectName:"researchMethod";Layout.fillWidth:true
            model:studio.methods;textRole:"method";enabled:!studio.busy
            Accessible.name:"Scientific method"
        }
        Label {
            Layout.fillWidth:true;wrapMode:Text.Wrap;color:studio.ink
            visible:!!studio.selected.description;text:studio.selected.description || ""
        }
        Label {
            Layout.fillWidth:true;wrapMode:Text.Wrap;color:studio.muted
            visible:studio.selected.route==="training" && (!studio.trusted || !studio.vault)
            text:"Enable Trusted Local Research and select a sealed dataset in Data Hub."
        }
        Label {
            Layout.fillWidth:true;wrapMode:Text.Wrap;color:studio.muted
            visible:studio.selected.executable===false && studio.selected.method!=="adjust_pvalues"
            text:"Execution unavailable: "+(studio.selected.route || "").replace(/_/g," ")+"."
        }
        Label {
            Layout.fillWidth:true;wrapMode:Text.Wrap;color:studio.ink
            visible:studio.fields.ordered===true
            text:studio.fields.uniformly_sampled ? "Requires a chronological split with uniformly spaced timestamps." : "Requires a chronological training split."
        }
        Repeater {
            id:bindingRepeater;model:studio.fields.bindings || []
            delegate:ColumnLayout {
                id:bindingRow
                required property var modelData
                Layout.fillWidth:true
                function selection() {
                    if(!modelData.matrix) return single.currentIndex<0 ? "" : single.currentText
                    var result=[]
                    for(var i=0;i<multi.count;i++) {
                        var item=multi.itemAt(i)
                        if(item && item.checked) result.push(item.text)
                    }
                    return result
                }
                Label {text:bindingRow.modelData.name+" · "+bindingRow.modelData.role; color:studio.ink;Layout.fillWidth:true}
                ComboBox {
                    id:single;objectName:"researchBinding_"+bindingRow.modelData.name;visible:!bindingRow.modelData.matrix;Layout.fillWidth:true
                    model:bindingRow.modelData.columns;currentIndex:-1
                    enabled:!studio.busy;Accessible.name:bindingRow.modelData.name
                }
                Flow {
                    Layout.fillWidth:true;visible:bindingRow.modelData.matrix;spacing:6
                    Repeater {
                        id:multi;model:bindingRow.modelData.matrix ? bindingRow.modelData.columns : []
                        delegate:CheckBox {
                            required property string modelData
                            text:modelData;enabled:!studio.busy
                        }
                    }
                }
                Label {
                    visible:bindingRow.modelData.columns.length===0
                    text:"No compatible column";color:studio.muted
                }
            }
        }
        Repeater {
            id:parameterRepeater;model:studio.selected.executable ? (studio.fields.parameters || []) : []
            delegate:ColumnLayout {
                required property var modelData
                property alias entered:entry.text
                Layout.fillWidth:true
                Label {text:modelData.name+(modelData.required?" · required":"");color:studio.ink}
                TextField {
                    id:entry;objectName:"researchParameter_"+modelData.name;Layout.fillWidth:true;enabled:!studio.busy
                    text:modelData.default;placeholderText:modelData.hint || "JSON value (quote text; blank = default)"
                    Accessible.name:modelData.name
                }
            }
        }
        ColumnLayout {
            visible:studio.selected.method==="adjust_pvalues"
            Layout.fillWidth:true
            Label { text:"Select saved scalar-p-value results from the same sealed dataset. Define the hypothesis family before interpreting adjusted values."; wrapMode:Text.Wrap;Layout.fillWidth:true;color:studio.muted }
            Repeater {
                id:familyResults;model:studio.selected.method==="adjust_pvalues"?studio.history:[]
                delegate:CheckBox { required property string modelData; text:modelData;Layout.fillWidth:true }
            }
            ComboBox {id:adjustMethod;model:["holm","bonferroni","hochberg","bh","by"];Layout.fillWidth:true}
            TextField {id:adjustAlpha;text:"0.05";placeholderText:"Alpha";Layout.fillWidth:true;Accessible.name:"Family alpha"}
            Button {
                text:"Adjust verified family";enabled:studio.trusted && studio.vault!=="" && studio.history.length>=2
                onClicked:{
                    var keys=[]
                    for(var i=0;i<familyResults.count;i++){var v=familyResults.itemAt(i);if(v.checked)keys.push(v.modelData)}
                    if(keys.length<2){studio.notice="Select at least two results.";return}
                    studio.outcome=studio.bridge.researchAdjust(studio.vault,keys,adjustMethod.currentText,Number(adjustAlpha.text))
                    studio.notice=studio.outcome.status==="READY"?"Verified exploratory family adjustment":studio.outcome.message
                }
            }
        }
        RowLayout {
            Layout.fillWidth:true
            visible:studio.selected.method!=="adjust_pvalues"
            Button {
                objectName:"researchRun"
                highlighted:true;Layout.fillWidth:true
                text:studio.busy?"Computing…":studio.selected.route==="design"?"Calculate prospective design":"Run train-only research"
                enabled:!studio.busy && studio.selected.executable===true &&
                        (studio.selected.route==="design" || (studio.trusted && studio.vault!==""))
                onClicked:studio.submit()
            }
            Button {text:"Cancel";visible:studio.busy;onClicked:studio.bridge.researchCancel(studio.job)}
        }
        Label {objectName:"researchNotice";text:studio.notice;color:studio.accent;Layout.fillWidth:true;wrapMode:Text.Wrap}
        RowLayout {
            visible:studio.trusted && studio.vault!=="";Layout.fillWidth:true
            ComboBox {
                id:historyPicker;Layout.fillWidth:true;model:studio.history
                Accessible.name:"Saved research receipt";enabled:!studio.busy
            }
            Button {
                text:"Open saved result";enabled:historyPicker.currentIndex>=0 && !studio.busy
                onClicked:{studio.outcome=studio.bridge.researchRead(historyPicker.currentText);studio.notice=studio.outcome.status==="READY"?"Verified saved receipt":studio.outcome.message}
            }
            Button {text:"Refresh";onClicked:studio.refreshHistory()}
        }
        Label {
            visible:!!studio.outcome.artifact;text:"Audit artifact: "+(studio.outcome.artifact || "")
            color:studio.ink;Layout.fillWidth:true;wrapMode:Text.Wrap
        }
        Button {text:"Export verified receipt";visible:!!studio.outcome.artifact;onClicked:exportDialog.open()}
        GridLayout {
            visible:studio.metrics.length>0
            columns: Math.max(2, studio.width>720?4:2)
            Layout.fillWidth:true
            Repeater {
                model:studio.metrics
                delegate:ColumnLayout {
                    required property var modelData
                    Layout.fillWidth:true
                    Label {text:modelData.key;Layout.fillWidth:true;wrapMode:Text.Wrap;color:studio.muted}
                    Label {text:modelData.value;Layout.fillWidth:true;wrapMode:Text.Wrap;color:studio.ink;font.bold:true}
                }
            }
        }
        ScientificPlot {
            visible:studio.series.points.length>0 && !!studio.outcome.artifact
            Layout.fillWidth:true;Layout.preferredHeight:visible?290:0
            points:studio.series.points
            caption:studio.series.label || ""
            xLabel:studio.series.xLabel || "";yLabel:studio.series.yLabel || ""
            numericX:true;sourceLabel:"Audited training result";provenance:studio.outcome.sha256 || ""
            ink:studio.ink;accent:studio.accent;surface:studio.raised;borderInk:studio.borderInk
            exportAllowed:false
        }
        ScrollView {
            visible:!!studio.outcome.output || !!studio.outcome.payload
            Layout.fillWidth:true;Layout.preferredHeight:250;clip:true
            TextArea {
                objectName:"researchResult";readOnly:true;selectByMouse:true;wrapMode:TextEdit.WrapAnywhere
                text: {
                    var r=studio.outcome.output ? studio.outcome.output.receipt.payload : studio.outcome.payload
                    if(!r) return ""
                    var value=JSON.stringify(r,null,2)
                    return value.length>24000 ? value.slice(0,24000)+"\n… Preview limited; export full verified receipt." : value
                }
            }
        }
    }
}
