pragma Singleton

import QtQuick
import Quickshell

// Globo de la barra abierto con clic (LiquidPopup con cerrarFuera). Al abrirse otro, el anterior se cierra
// (la barra está en la lista del enganche de foco: un clic en ella no lo cierra por sí solo).
Singleton {
    property var abierto: null
}
