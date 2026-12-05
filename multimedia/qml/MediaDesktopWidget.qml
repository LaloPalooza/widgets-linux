import qs.modules.ii.lalo
import qs.modules.ii.multimedia
import QtQuick

DesktopWidget {
    name: "media"
    wanted: MediaState.desk
    defaultX: 500
    content: Component { MediaView { framed: true } }
}
