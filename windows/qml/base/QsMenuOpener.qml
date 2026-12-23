import QtQml
QtObject { property var menu: null; readonly property var children: menu?.children ?? ({ values: [] }) }
