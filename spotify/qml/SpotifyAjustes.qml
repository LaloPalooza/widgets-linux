pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.spotify
import QtQuick
import QtQuick.Layouts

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
    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colSubtext
        text: "Sin Premium, Spotify no deja controlar la reproducción por la API: tocar una canción la abre en la app y "
              + "«Agregar a la fila» no está disponible. Lo demás (ver la fila, playlists, buscar, agregar y quitar canciones) sí."
    }
}
