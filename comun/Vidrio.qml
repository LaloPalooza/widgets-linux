import qs.modules.common
import QtQuick
import Quickshell
import Quickshell.Widgets

// "Vidrio" sin desenfoque en vivo: muestra la parte del fondo desenfocado (Desenfoque.ruta) que queda detrás
// de este elemento, con el tinte encima. Es una imagen fija: no cuesta nada por cuadro.
ClippingRectangle {
    id: v
    property color tinte: "transparent"
    property bool derecha: false                // la ventana está pegada al borde derecho de la pantalla
    property bool bajoBarra: false              // ventana anclada arriba y abajo: empieza donde acaba la barra
    readonly property var pantalla: QsWindow.window?.screen ?? null
    readonly property real anchoPantalla: pantalla?.width ?? 1920
    readonly property real altoPantalla: pantalla?.height ?? 1080
    color: "transparent"
    visible: Modo.optimizado && Desenfoque.ruta !== ""   // modo normal: desenfoca Hyprland en vivo

    // Posición en pantalla: dentro de la ventana + dónde está la ventana (capas pegadas a los bordes)
    property point enVentana: Qt.point(0, 0)
    readonly property var ventana: QsWindow.window
    readonly property real ox: v.derecha && ventana ? v.anchoPantalla - ventana.width : 0
    readonly property real oy: v.bajoBarra && ventana && !Config.options.bar.bottom ? v.altoPantalla - ventana.height : 0
    function medir() {
        const p = v.mapToItem(null, 0, 0)
        v.enVentana = Qt.point(p.x, p.y)
    }
    onWidthChanged: medir()
    onHeightChanged: medir()
    onXChanged: medir()
    onYChanged: medir()
    Component.onCompleted: medir()

    Image {
        x: -v.enVentana.x - v.ox
        y: -v.enVentana.y - v.oy
        width: v.anchoPantalla
        height: v.altoPantalla
        source: Desenfoque.ruta
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: true
        smooth: true
    }
    Rectangle {
        anchors.fill: parent
        color: v.tinte
    }
}
