import QtQml
QtObject {
    property bool active: false
    property string config; property string configDirectory; property string user
    property string message: ""
    property bool responseRequired: false; property bool responseVisible: false; property bool messageIsError: false
    signal pamMessage(); signal completed(int result); signal error(int error)
    function start() { return false }
    function abort() {}
    function respond(r) {}
}
