pragma Singleton
import QtQml
QtObject {
    function definitionForName(n) { return null }
    function definitionForFileName(n) { return null }
    function theme(n) { return null }
    readonly property var themes: []
    readonly property var definitions: []
}
