import QtQml
import LaloNucleo
// Windows no deja sustituir su pantalla de bloqueo: se pide la suya
QtObject {
    id: raiz
    default property Component surface
    property bool locked: false
    readonly property bool secure: false
    signal unlock()
    onLockedChanged: if (locked) { Capas.bloquear(); Qt.callLater(() => { raiz.locked = false }) }
}
