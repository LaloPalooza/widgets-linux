pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.spotify
import QtQuick
import QtQuick.Layouts
import Quickshell

// Sección «Spotify» del panel de Ajustes: conectar la cuenta (API web de Spotify, permiso OAuth sin contraseña).
ColumnLayout {
    id: root

    readonly property bool busy: cid.activeFocus
    spacing: 6

    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Appearance.colors.colSubtext
        font.pixelSize: Appearance.font.pixelSize.smaller
        text: "La fila, tus playlists y la búsqueda necesitan la API de Spotify (una sola vez):\n"
              + "1. Entra a developer.spotify.com/dashboard con tu cuenta y crea una app (nombre: Lalo widgets).\n"
              + "2. Redirect URI: http://127.0.0.1:8767/callback  ·  API: Web API.\n"
              + "3. Copia su Client ID aquí y pulsa «Conectar». Se abre el navegador para autorizar."
    }
    RippleButton {                          // instrucciones paso a paso (la misma página que abre el instalador)
        implicitHeight: 32; implicitWidth: 190
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colLayer2
        colBackgroundHover: Appearance.colors.colLayer2Hover
        onClicked: Quickshell.execDetached(["xdg-open", SpotifyState.base + "/lalo-widgets/spotify-LEEME.html"])
        contentItem: RowLayout {
            spacing: 6
            Item { Layout.fillWidth: true }
            MaterialSymbol { text: "menu_book"; iconSize: 17; color: Appearance.colors.colOnLayer1 }
            StyledText { text: "Ver instrucciones"; color: Appearance.colors.colOnLayer1 }
            Item { Layout.fillWidth: true }
        }
    }
    RowLayout {
        spacing: 6
        ToolbarTextField {
            id: cid
            Layout.fillWidth: true
            Layout.fillHeight: false
            implicitHeight: 36
            placeholderText: "Client ID"
            text: SpotifyState.ajustes.client_id ?? ""
            colBackground: Appearance.colors.colLayer2
            onEditingFinished: if (text.trim() !== (SpotifyState.ajustes.client_id ?? "")) SpotifyState.poner("client_id", text.trim())
        }
    }
    RowLayout {
        spacing: 8
        StyledText {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Appearance.colors.colOnLayer0
            text: SpotifyState.sesion ? "Conectado" + (SpotifyState.usuario ? " como " + SpotifyState.usuario.nombre
                  + (SpotifyState.usuario.premium ? " (Premium)" : " (sin Premium)") : "") : "Sin conectar"
        }
        RippleButton {
            implicitHeight: 34; implicitWidth: 120
            buttonRadius: Appearance.rounding.full
            colBackground: Appearance.colors.colPrimary
            colBackgroundHover: Appearance.colors.colPrimaryHover
            enabled: cid.text.trim() !== ""
            onClicked: {
                if (cid.text.trim() !== (SpotifyState.ajustes.client_id ?? "")) SpotifyState.poner("client_id", cid.text.trim())
                SpotifyState.sesion ? SpotifyState.salirSesion() : SpotifyState.entrar()
            }
            contentItem: StyledText { text: SpotifyState.sesion ? "Desconectar" : "Conectar"; horizontalAlignment: Text.AlignHCenter
                                      verticalAlignment: Text.AlignVCenter; color: Appearance.m3colors.m3onPrimary }
        }
    }
    // Ancho del reproductor de la barra (el de end-4, junto al icono de Spotify)
    ColumnLayout {
        Layout.fillWidth: true
        Layout.topMargin: 6
        spacing: 0
        RowLayout {
            StyledText { Layout.fillWidth: true; text: "Ancho del reproductor de la barra"; color: Appearance.colors.colOnLayer0 }
            StyledText { text: "+" + SpotifyState.anchoReproductor + " px"; font.pixelSize: Appearance.font.pixelSize.smaller
                         color: Appearance.colors.colSubtext }
        }
        StyledSlider {
            id: ancho
            Layout.fillWidth: true
            configuration: StyledSlider.Configuration.S
            from: 0; to: 320
            stopIndicatorValues: [320]
            value: SpotifyState.ajustes.ancho_reproductor ?? 120
            usePercentTooltip: false
            tooltipContent: "+" + Math.round(value) + " px"
            onMoved: SpotifyState.anchoVivo = Math.round(value / 10) * 10
            onPressedChanged: if (!pressed && SpotifyState.anchoVivo >= 0) {
                SpotifyState.poner("ancho_reproductor", SpotifyState.anchoVivo)
                SpotifyState.anchoVivo = -1
            }
        }
        StyledText { Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: Appearance.font.pixelSize.smallest
                     color: Appearance.colors.colSubtext
                     text: "Más ancho = se lee más del nombre de la canción. Los espacios de trabajo se recorren la mitad." }
    }
    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colSubtext
        text: "Desde 2026 Spotify pide Premium al dueño de la app: sin Premium, el desplegable solo muestra lo que suena "
              + "(atrás, pausa, adelante). El aleatorio inteligente solo se enciende en la app de Spotify; aquí se ve."
    }
}
