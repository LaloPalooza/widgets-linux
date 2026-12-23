import QtQuick
import QtQuick.Window
import Quickshell
import LaloNucleo

// Ventana de capa (barra, paneles): se coloca sola según anchors, margins y las zonas reservadas (ventana.py)
Window {
    id: raiz
    property var screen: Quickshell.screens[0] ?? null
    transientParent: null                       // si no, Qt esconde las que crea un Loader (su padre no tiene ventana)
    property real implicitWidth: 100
    property real implicitHeight: 100
    property Lados anchors: Lados {}
    property Orillas margins: Orillas {}
    property real exclusiveZone: 0
    property int exclusionMode: ExclusionMode.Auto
    property QtObject mask: null
    property bool focusable: false
    property string reloadableId
    property bool aboveWindows: true
    readonly property bool backingWindowVisible: visible
    readonly property real devicePixelRatio: Screen.devicePixelRatio
    signal closed()
    signal resourcesLost()
    signal windowTransformChanged()

    flags: Capas.banderas
    color: "white"
    visible: true

    function mapFromItem(item, x, y) { return item.mapToItem(null, x, y) }
    function itemRect(item) { return item.mapToItem(null, 0, 0, item.width, item.height) }
    function itemPosition(item) { return item.mapToItem(null, 0, 0) }

    function _dentro(px, py) { return mask ? mask.dentro(px, py) : true }
    function _datos() {
        return [anchors.left, anchors.top, anchors.right, anchors.bottom, margins.left, margins.top, margins.right, margins.bottom,
                implicitWidth, implicitHeight, exclusiveZone, exclusionMode]
    }
    Component.onCompleted: Capas.agregar(raiz, "panel")
    Component.onDestruction: Capas.quitar(raiz)
    onImplicitWidthChanged: Capas.colocar(raiz)
    onImplicitHeightChanged: Capas.colocar(raiz)
    onScreenChanged: Capas.colocar(raiz)
    onVisibleChanged: Capas.colocar(raiz)
    onExclusiveZoneChanged: Capas.colocar(raiz)
    onExclusionModeChanged: Capas.colocar(raiz)
    onAnchorsChanged: Capas.colocar(raiz)
    property string _lados: `${anchors.left} ${anchors.right} ${anchors.top} ${anchors.bottom} ${margins.left} ${margins.right} ${margins.top} ${margins.bottom}`
    on_LadosChanged: Capas.colocar(raiz)
}
