import QtQml
import LaloNucleo

QtObject {
    id: raiz
    property bool active: false
    property var windows: []
    signal cleared()
    onActiveChanged: Capas.enganchar(raiz, active)
    Component.onCompleted: Capas.enganchar(raiz, active)
    Component.onDestruction: Capas.enganchar(raiz, false)
    function soltar() { active = false; cleared() }
}
