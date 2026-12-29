import QtQml

// Como LazyLoader de Quickshell: crea el componente cuando «active» y lo destruye al apagarse
QtObject {
    id: raiz
    default property Component component
    property string reloadableId
    property string source: ""
    property bool active: false
    property bool activeAsync: active
    property bool loading: active
    property QtObject item: null
    property bool _listo: false

    onActiveAsyncChanged: if (activeAsync && !active) active = true
    onActiveChanged: _ver()
    onComponentChanged: _ver()
    Component.onCompleted: { _listo = true; _ver() }
    Component.onDestruction: if (item) item.destroy()

    function _ver() {
        if (!_listo) return
        if (active && !item) {
            const c = component ?? (source ? Qt.createComponent(source) : null)
            if (!c) return
            item = c.createObject(raiz)
            if (!item) console.warn("LazyLoader:", c.errorString())
        } else if (!active && item) {
            const v = item
            item = null
            v.destroy()
        }
    }
}
