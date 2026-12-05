import qs.modules.ii.ajustes
import qs.modules.ii.lalo
import QtQuick

DesktopWidget {
    name: "ajustes"
    wanted: Cristal.escritorio
    defaultX: 60
    defaultY: 560
    content: Component { AjustesPanel {} }
}
