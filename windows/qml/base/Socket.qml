import QtQml
import LaloNucleo
// Solo existe el de Hyprland para preguntar dónde está el cursor; los servicios de Linux (Luna, PozolPhone) no contestan
QtObject {
    id: raiz
    property string path: ""
    property bool connected: false
    property QtObject parser: null
    readonly property bool _hypr: path.indexOf("/hypr/") >= 0
    signal error(int error)
    onConnectedChanged: if (connected && !_hypr) Qt.callLater(() => { raiz.connected = false })
    function write(t) {
        if (!_hypr || String(t).indexOf("cursorpos") < 0) return
        const p = Capas.cursor()
        Qt.callLater(() => { raiz.parser?.read(`"x": ${p.x},`); raiz.parser?.read(`"y": ${p.y}`); raiz.connected = false })
    }
    function flush() {}
}
