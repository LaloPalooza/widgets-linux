import QtQuick

QtObject {
    id: raiz
    default property list<QtObject> regions
    property Item item: null
    property real x: 0
    property real y: 0
    property real width: 0
    property real height: 0
    property real radius: 0
    property int shape: 0
    property int intersection: 0

    // ¿El punto (de la ventana) cae en la región?
    function dentro(px, py) {
        let r = false
        if (item) {
            if (item.visible) { const q = item.mapFromItem(null, px, py); r = q.x >= 0 && q.y >= 0 && q.x < item.width && q.y < item.height }
        } else r = width > 0 && px >= x && py >= y && px < x + width && py < y + height
        for (const h of regions) {
            const d = h?.dentro(px, py) ?? false
            r = h?.intersection === 1 ? r && !d : r || d
        }
        return r
    }
}
