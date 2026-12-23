import QtQml
// Tipos de Quickshell sin equivalente o que aquí no hacen falta
QtObject {
    default property list<QtObject> children
    property var objects; property var node; property bool enabled; property var window
    property var menu; property var anchor; property string path; property bool connected; property var parser
    signal opened(); signal closed()
    function open() {}
    function close() {}
    function write(t) {}
    function flush() {}
}
