import qs.modules.ii.lalo
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Window

DesktopWidget {
    name: "sistema"
    wanted: SistemaState.desk
    defaultX: 1400
    defaultY: 55
    content: Component {
        SistemaPanel {
            desktop: true
            implicitHeight: Math.min(naturalHeight, Screen.height - 60)
        }
    }
}
