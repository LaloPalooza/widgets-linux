import QtQml
QtObject {
    property bool isSeparator: false; property bool enabled: true; property string text; property string icon
    property int buttonType: 0; property int checkState: 0; property bool hasChildren: false; property var children
    signal triggered()
    function display(w, x, y) {}
}
