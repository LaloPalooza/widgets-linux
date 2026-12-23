import QtQml
import Quickshell
import LaloNucleo
QtObject {
    id: raiz
    property bool keepOnReload; property bool actionsSupported; property bool actionIconsSupported
    property bool bodySupported; property bool bodyMarkupSupported; property bool bodyHyperlinksSupported
    property bool bodyImagesSupported; property bool imageSupported; property bool persistenceSupported; property bool inlineReplySupported
    property var extraHints: []
    readonly property var trackedNotifications: Avisos.modelo
    signal notification(var notification)
    property Connections _c: Connections { target: Avisos; function onNuevo(n) { raiz.notification(n) } }
}
