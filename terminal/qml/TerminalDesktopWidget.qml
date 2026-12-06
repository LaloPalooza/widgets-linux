import qs.modules.ii.lalo
import qs.modules.ii.terminal
import QtQuick
import Quickshell.Wayland

DesktopWidget {
    name: "terminal"
    wanted: TermState.desk
    keyboard: WlrKeyboardFocus.OnDemand
    defaultX: 540
    defaultY: 420
    content: Component { TerminalPanel { framed: true; implicitWidth: 580; implicitHeight: 380 } }
}
