import QtQuick
import QtQuick.Window
import Quickshell
import LaloNucleo

Window {
    id: raiz
    property var screen: anchor.window?.screen ?? null
    property real implicitWidth: 100
    property real implicitHeight: 100
    property Ancla anchor: Ancla {}
    property QtObject mask: null
    property bool grabFocus: false
    readonly property bool backingWindowVisible: visible
    signal closed()
    signal windowTransformChanged()
    flags: Capas.banderas
    color: "white"
    visible: false
    function mapFromItem(item, x, y) { return item.mapToItem(null, x, y) }
    function _dentro(px, py) { return mask ? mask.dentro(px, py) : true }
    function _datos() {
        const it = anchor.item, w = it ? it.Window.window : anchor.window
        let r = anchor.rect
        if (it) { const b = it.mapToItem(null, 0, 0, it.width, it.height); r = Qt.rect(b.x + r.x, b.y + r.y, r.width || b.width, r.height || b.height) }
        return w ? [w.x, w.y, r.x, r.y, r.width, r.height, anchor.edges, anchor.gravity, implicitWidth, implicitHeight] : []
    }
    Component.onCompleted: Capas.agregar(raiz, "globo")
    Component.onDestruction: Capas.quitar(raiz)
    onImplicitWidthChanged: Capas.colocar(raiz)
    onImplicitHeightChanged: Capas.colocar(raiz)
    onVisibleChanged: Capas.colocar(raiz)
    property string _ancla: `${anchor.item} ${anchor.window} ${anchor.rect} ${anchor.edges} ${anchor.gravity}`
    on_AnclaChanged: Capas.colocar(raiz)
}
