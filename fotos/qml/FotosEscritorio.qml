import qs.modules.ii.fotos
import qs.modules.ii.lalo
import QtQuick

// Widget de fotos en el escritorio (autorizado por Lalo como excepción a "sin widgets de escritorio").
DesktopWidget {
    name: "fotos"
    wanted: FotosState.ajustes.escritorio
    defaultX: 60
    defaultY: 420
    content: Component { FotosVista {} }
    Component.onCompleted: Secciones.agregar({ id: "fotos", titulo: "Fotos", simbolo: "photo_library",
                                               url: Qt.resolvedUrl("FotosAjustes.qml"), orden: 10 })
}
