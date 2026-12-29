pragma Singleton

import QtQuick
import Quickshell

// Estado del menú de apps (lo comparten el menú, el botón de la barra y el atajo Super+Z)
Singleton {
    property bool abierto: false
}
