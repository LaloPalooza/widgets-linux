import QtQml

// Un objeto por cada elemento de «model», con la propiedad modelData
QtObject {
    id: raiz
    default property Component delegate
    property string reloadableId
    property var model: []
    property list<QtObject> instances: []
    property var _de: []
    property bool _listo: false
    onModelChanged: _ver()
    onDelegateChanged: _ver()
    Component.onCompleted: { _listo = true; _ver() }
    Component.onDestruction: _de.forEach(x => x.o?.destroy())

    function _ver() {
        if (!_listo || !delegate) return
        const nuevos = Array.from(model && typeof model.values !== "function" ? model.values ?? model : model ?? [])
        const quedan = _de.slice(), hechos = []
        for (const m of nuevos) {
            const i = quedan.findIndex(x => x.m === m)
            if (i >= 0) hechos.push(quedan.splice(i, 1)[0])
            else {
                const o = delegate.createObject(raiz, { modelData: m })
                if (!o) console.warn("Variants:", delegate.errorString())
                hechos.push({ m: m, o: o })
            }
        }
        quedan.forEach(x => x.o?.destroy())
        _de = hechos
        instances = hechos.map(x => x.o)
    }
}
