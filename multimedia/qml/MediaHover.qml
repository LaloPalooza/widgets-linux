import qs
import qs.modules.ii.multimedia
import QtQuick

// Se coloca sobre la canción de la barra: abre el menú al pasar el mouse.
Item {
    id: root

    HoverHandler {
        id: handler
        onHoveredChanged: {
            if (hovered) MediaState.anchor = root
            MediaState.anchorHovered = hovered
        }
    }
    Timer {
        interval: 150
        running: handler.hovered
        onTriggered: GlobalStates.mediaControlsOpen = true
    }
    Component.onCompleted: if (!MediaState.anchor) MediaState.anchor = root
}
