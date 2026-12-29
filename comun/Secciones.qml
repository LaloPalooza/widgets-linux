pragma Singleton

import QtQuick
import Quickshell

// Registro de secciones del panel de Ajustes. Cada módulo agrega la suya al cargarse
// (así Ajustes no depende de módulos que quizá no estén instalados).
Singleton {
    id: root

    property var lista: []        // [{ id, titulo, simbolo, url, orden }]

    function agregar(seccion) {
        if (lista.some(s => s.id === seccion.id)) return
        lista = [...lista, seccion].sort((a, b) => (a.orden ?? 50) - (b.orden ?? 50))
    }
}
