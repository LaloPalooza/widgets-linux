import QtQuick
QtObject {
    property var window: null
    property Item item: null
    property rect rect: Qt.rect(0, 0, 0, 0)
    property int edges: 3        // Top | Left
    property int gravity: 12     // Bottom | Right
    property int adjustment: 3
    property Orillas margins: Orillas {}
    signal anchoring()
    function updateAnchor() { }
}
