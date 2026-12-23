pragma Singleton

import qs.modules.common
import QtQuick
import Quickshell
import Quickshell.Io

// Transparencia de todo, en un solo sitio. La mueve el panel de ajustes y se guarda.
// t* = transparencia (0 = sólido). desenfoque = nivel de la imagen prerenderizada (Desenfoque.qml).
Singleton {
    id: root

    readonly property real maximo: 0.9
    readonly property real tBarra: limite(saved.barra)
    readonly property real tWidgets: limite(saved.widgets)
    readonly property real tIzquierda: limite(saved.izquierda)
    readonly property real tDerecha: limite(saved.derecha)
    readonly property real tInferior: limite(saved.inferior)
    readonly property bool escritorio: saved.escritorio
    readonly property real desenfoque: Math.max(0, Math.min(1, saved.desenfoque))   // 0-1: lo usa Desenfoque

    readonly property color tinte: Appearance.m3colors.m3background
    readonly property color texto: Appearance.colors.colOnLayer0
    readonly property color borde: tono(texto, 0.14)
    readonly property color fondo: tono(tinte, 1 - tWidgets)              // widgets
    readonly property color fondoIzquierda: tono(tinte, 1 - tIzquierda)   // barra lateral
    readonly property color fondoInferior: tono(tinte, 1 - tInferior)     // barra de sistema

    function limite(value) { return Math.max(0, Math.min(maximo, value || 0)) }
    function tono(c, alpha) { return Qt.rgba(c.r, c.g, c.b, alpha) }
    function capa(c, t) { return Qt.rgba(c.r, c.g, c.b, c.a * (1 - t)) }  // sobre un color de end-4
    function recuadro(t) { return tono(tinte, 0.4 * (1 - t)) }
    function enBarra(c) { return capa(c, tBarra) }
    function recuadroBarra(c) { return capa(c, tBarra * 0.6) }
    function enDerecha(c) { return capa(c, tDerecha) }
    function recuadroDerecha(c) { return capa(c, tDerecha * 0.6) }
    function recuadroIzquierda(c) { return capa(c, tIzquierda) }

    function poner(zona, t) {          // "barra", "widgets", "izquierda", "derecha", "inferior"
        saved[zona] = limite(t)
        guardar.restart()
    }
    function ponerDesenfoque(nivel) {
        saved.desenfoque = Math.max(0, Math.min(1, nivel))
        guardar.restart()
    }
    function ponerEscritorio(value) {
        saved.escritorio = value
        guardar.restart()
    }

    Timer { id: guardar; interval: 400; onTriggered: file.writeAdapter() }

    FileView {
        id: file
        path: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/lalo-widgets/cristal.json"
        watchChanges: true
        onFileChanged: reload()
        JsonAdapter {
            id: saved
            property real barra: 0          // la barra de end-4 empieza como está
            property real widgets: 0.5
            property real izquierda: 0.5
            property real derecha: 0.5
            property real inferior: 0.5
            property bool escritorio: false
            property real desenfoque: 0.4
        }
    }
    readonly property color suave: tono(texto, 0.72)   // texto secundario que sí se lee sobre el vidrio
}
