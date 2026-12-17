pragma ComponentBehavior: Bound

import qs.modules.ii.spotify
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell.Services.Mpris

// Desplegable de Spotify: lo que suena arriba y UNA vista abajo (Fila, Playlists o Buscar). Tamaño fijo: cambiar de
// vista, abrir una playlist o un menú nunca cambia el tamaño de la ventana.
Item {
    id: root

    property bool shown: true
    readonly property bool busy: campo.activeFocus || nombreNueva.activeFocus || menu.visible || selector.visible
    readonly property var j: SpotifyState.jugador
    property var elegida: null            // canción del menú de acciones
    property var desdePlaylist: null      // playlist editable donde está la canción elegida (para «Quitar»)
    property string contextoElegida: ""

    implicitWidth: 420
    implicitHeight: 600
    width: implicitWidth
    height: implicitHeight

    Component.onCompleted: SpotifyState.visible = true
    Component.onDestruction: SpotifyState.visible = false
    onShownChanged: SpotifyState.visible = shown

    function minutos(ms) { const s = Math.round(ms / 1000); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") }
    function abrirMenu(c, pl, ctx) {
        elegida = c; desdePlaylist = pl; contextoElegida = ctx ?? ""; menu.visible = true
        SpotifyState.consultarGusta(c.uri)
    }

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string ayuda
        property bool activo: false
        property int tam: 32
        property bool relleno: false
        property color tinte: Appearance.colors.colOnLayer1
        property bool punto: false          // puntito debajo: modo encendido (como en la app de Spotify)
        implicitWidth: tam; implicitHeight: tam
        buttonRadius: Appearance.rounding.full
        colBackground: activo ? Appearance.colors.colPrimary : "transparent"
        colBackgroundHover: activo ? Appearance.colors.colPrimaryHover : Appearance.colors.colLayer1Hover
        contentItem: MaterialSymbol {
            text: b.simbolo; iconSize: b.tam * 0.58; fill: b.activo || b.relleno ? 1 : 0
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            color: b.activo ? Appearance.m3colors.m3onPrimary : b.tinte
            opacity: b.enabled ? 1 : 0.4
        }
        Rectangle { visible: b.punto; width: 4; height: 4; radius: 2; color: b.tinte
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 1 } }
        StyledToolTip { text: b.ayuda; visible: b.ayuda !== "" && b.hovered }
    }
    component Pestana: RippleButton {
        id: p
        property string clave
        property string texto
        property string simbolo
        Layout.fillWidth: true
        implicitHeight: 34
        buttonRadius: Appearance.rounding.full
        toggled: SpotifyState.vista === clave
        colBackground: Appearance.colors.colLayer1
        onClicked: { SpotifyState.vista = clave; if (clave === "playlists" && !SpotifyState.playlists.length) SpotifyState.cargarPlaylists() }
        contentItem: RowLayout {
            spacing: 6
            Item { Layout.fillWidth: true }
            MaterialSymbol { text: p.simbolo; iconSize: 17; color: p.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1 }
            StyledText { text: p.texto; font.pixelSize: Appearance.font.pixelSize.small
                         color: p.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1 }
            Item { Layout.fillWidth: true }
        }
    }
    component Portada: Rectangle {
        property string fuente
        property real lado: 40
        property string simbolo: "music_note"
        implicitWidth: lado; implicitHeight: lado
        radius: Appearance.rounding.small
        color: Appearance.colors.colSecondaryContainer
        clip: true
        Image { id: im; anchors.fill: parent; source: parent.fuente; fillMode: Image.PreserveAspectCrop
                asynchronous: true; sourceSize { width: 128; height: 128 } }
        MaterialSymbol { visible: im.status !== Image.Ready; anchors.centerIn: parent; text: parent.simbolo
                         iconSize: parent.lado * 0.5; color: Appearance.colors.colOnSecondaryContainer }
    }
    // Fila de canción: toque = reproducir; botón de tres puntos = acciones
    component FilaCancion: RippleButton {
        id: f
        required property var c
        property var pl: null
        property string ctx: ""
        property string numero: ""
        property bool actual: false
        signal tocar()
        implicitHeight: 52
        buttonRadius: Appearance.rounding.normal
        colBackground: actual ? Appearance.colors.colSecondaryContainer : "transparent"
        colBackgroundHover: Appearance.colors.colLayer1Hover
        onClicked: f.tocar()
        contentItem: RowLayout {
            spacing: 10
            StyledText {
                visible: f.numero !== ""
                Layout.preferredWidth: 18
                horizontalAlignment: Text.AlignRight
                text: f.numero; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext
            }
            Portada { fuente: f.c.imagen; lado: 40 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: f.c.titulo
                             color: f.actual ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer1 }
                StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: f.c.artista
                             font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
            }
            StyledText { text: root.minutos(f.c.ms); font.pixelSize: Appearance.font.pixelSize.smallest; color: Appearance.colors.colSubtext }
            Boton { simbolo: "more_vert"; tam: 30; onClicked: root.abrirMenu(f.c, f.pl, f.ctx) }
        }
    }

    ColumnLayout {
        anchors { fill: parent; margins: 16 }
        spacing: 10

        // ---------------- Lo que suena (MPRIS: al instante, sin API). Mismo alto que una canción de la lista: portada,
        // nombre con la barra de avance debajo (en vez del artista) y atrás / pausa / adelante. Sin repetir el
        // reproductor grande de la barra, que está justo al lado.
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 52
            radius: Appearance.rounding.normal
            color: Appearance.colors.colSecondaryContainer
            RowLayout {
                anchors { fill: parent; leftMargin: 8; rightMargin: 6 }
                spacing: 10
                Portada { fuente: root.j?.trackArtUrl ?? ""; lado: 40 }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 5
                    RowLayout {
                        spacing: 5
                        MaterialSymbol {        // indicador: esta es la que suena
                            text: root.j?.playbackState === MprisPlaybackState.Playing ? "graphic_eq" : "pause_circle"
                            iconSize: 16; color: Appearance.colors.colPrimary; visible: root.j !== null
                        }
                        StyledText { Layout.fillWidth: true; elide: Text.ElideRight
                                     text: root.j?.trackTitle || (SpotifyState.abierto ? "Nada sonando" : "Spotify cerrado")
                                     color: Appearance.colors.colOnSecondaryContainer }
                    }
                    Item {                      // barra de avance: clic para saltar
                        Layout.fillWidth: true
                        implicitHeight: 4
                        Rectangle { anchors.fill: parent; radius: 2; color: Appearance.colors.colOnSecondaryContainer; opacity: 0.18 }
                        Rectangle {
                            width: parent.width * Math.min(1, (root.j?.position ?? 0) / Math.max(1, root.j?.length ?? 1))
                            height: parent.height; radius: 2; color: Appearance.colors.colPrimary
                        }
                        MouseArea {
                            anchors.fill: parent; anchors.margins: -6
                            enabled: root.j?.canSeek ?? false
                            onClicked: m => root.j.position = (root.j.length ?? 0) * m.x / width
                        }
                    }
                }
                RowLayout {
                    spacing: 0
                    Boton {                     // me gusta (canción que suena)
                        simbolo: "favorite"; tam: 30; relleno: SpotifyState.gusta
                        tinte: SpotifyState.gusta ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer1
                        enabled: SpotifyState.sesion && SpotifyState.uriActual() !== ""
                        ayuda: SpotifyState.gusta ? "Quitar de Tus me gusta" : "Guardar en Tus me gusta"
                        onClicked: SpotifyState.alternarGusta(SpotifyState.uriActual(), SpotifyState.gusta)
                    }
                    Boton {                     // aleatorio: apagado / normal / inteligente
                        simbolo: SpotifyState.aleatorio === "inteligente" ? "auto_awesome" : "shuffle"; tam: 30
                        relleno: SpotifyState.aleatorio !== "apagado"
                        tinte: SpotifyState.aleatorio !== "apagado" ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer1
                        punto: SpotifyState.aleatorio !== "apagado"
                        enabled: SpotifyState.sesion || (root.j?.shuffleSupported ?? false)
                        ayuda: ({ apagado: "Aleatorio: apagado", normal: "Aleatorio: encendido",
                                  inteligente: "Aleatorio inteligente (se apaga desde la app)" })[SpotifyState.aleatorio]
                        onClicked: SpotifyState.cambiarAleatorio()
                    }
                }
                Boton { simbolo: "skip_previous"; tam: 30; enabled: root.j?.canGoPrevious ?? false; onClicked: root.j.previous() }
                Boton { simbolo: root.j?.playbackState === MprisPlaybackState.Playing ? "pause" : "play_arrow"; tam: 34; activo: true
                        enabled: root.j !== null; onClicked: root.j.togglePlaying() }
                Boton { simbolo: "skip_next"; tam: 30; enabled: root.j?.canGoNext ?? false; onClicked: root.j.next() }
            }
            // MPRIS no avisa del avance: se pide cada segundo, solo con el desplegable abierto y sonando
            Timer {
                interval: 1000; repeat: true
                running: root.shown && root.j?.playbackState === MprisPlaybackState.Playing
                onTriggered: root.j.positionChanged()
            }
        }

        RowLayout {
            spacing: 6
            Pestana { clave: "fila"; simbolo: "queue_music"; texto: "Fila" }
            Pestana { clave: "playlists"; simbolo: "library_music"; texto: "Playlists" }
            Pestana { clave: "buscar"; simbolo: "search"; texto: "Buscar" }
            Item { Layout.fillWidth: true }
            Boton {                             // la app «Música» a pantalla completa (video oficial detrás)
                simbolo: "open_in_full"; ayuda: "Abrir Música en grande"
                onClicked: Quickshell.execDetached(["sh", Quickshell.env("HOME") + "/.config/lalo-widgets/abrir-musica.sh"])
            }
        }

        // ---------------- Una vista a la vez, en un área de alto fijo
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true

            // Sin cuenta conectada
            ColumnLayout {
                visible: !SpotifyState.sesion
                anchors.centerIn: parent
                width: parent.width - 30
                spacing: 10
                MaterialSymbol { Layout.alignment: Qt.AlignHCenter; text: "link"; iconSize: 40; color: Appearance.colors.colSubtext }
                StyledText {
                    Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                    color: Appearance.colors.colSubtext
                    text: SpotifyState.ajustes.client_id
                          ? "Conecta tu cuenta de Spotify para ver la fila, tus playlists y buscar."
                          : "Falta conectar Spotify: pega tu Client ID en Ajustes → Spotify (los pasos vienen ahí)."
                }
                RippleButton {
                    Layout.alignment: Qt.AlignHCenter
                    visible: !!SpotifyState.ajustes.client_id
                    implicitHeight: 38; implicitWidth: 200
                    buttonRadius: Appearance.rounding.full
                    colBackground: Appearance.colors.colPrimary
                    colBackgroundHover: Appearance.colors.colPrimaryHover
                    onClicked: SpotifyState.entrar()
                    contentItem: StyledText { text: "Conectar Spotify"; horizontalAlignment: Text.AlignHCenter
                                              verticalAlignment: Text.AlignVCenter; color: Appearance.m3colors.m3onPrimary }
                }
            }

            StackLayout {
                visible: SpotifyState.sesion
                anchors.fill: parent
                currentIndex: ["fila", "playlists", "buscar"].indexOf(SpotifyState.vista)

                // ======== Fila
                ColumnLayout {
                    spacing: 4
                    StyledText { text: "A continuación"; font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colSubtext }
                    StyledListView {
                        id: listaFila
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 2
                        model: SpotifyState.fila
                        delegate: FilaCancion {
                            required property var modelData
                            required property int index
                            width: listaFila.width
                            c: modelData
                            numero: String(index + 1)
                            onTocar: SpotifyState.saltarA(index)
                        }
                        StyledText {
                            visible: listaFila.count === 0
                            anchors.centerIn: parent
                            text: SpotifyState.cargando ? "Cargando…" : SpotifyState.abierto ? "La fila está vacía" : "Spotify no está sonando"
                            color: Appearance.colors.colSubtext
                        }
                    }
                }

                // ======== Playlists (lista o una playlist abierta, en el mismo espacio)
                Item {
                    ColumnLayout {
                        anchors.fill: parent
                        visible: SpotifyState.plAbierta === null
                        spacing: 6
                        RowLayout {
                            spacing: 6
                            ToolbarTextField {
                                id: nombreNueva
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                implicitHeight: 36
                                placeholderText: "Nueva playlist…"
                                colBackground: Appearance.colors.colLayer1
                                onAccepted: { SpotifyState.crear(text); text = ""; focus = false }
                            }
                            Boton { simbolo: "add"; ayuda: "Crear playlist"; enabled: nombreNueva.text.trim() !== ""
                                    onClicked: { SpotifyState.crear(nombreNueva.text); nombreNueva.text = "" } }
                            Boton { simbolo: "refresh"; ayuda: "Actualizar"; onClicked: SpotifyState.cargarPlaylists() }
                        }
                        StyledListView {
                            id: listaPl
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            spacing: 2
                            model: SpotifyState.playlists
                            delegate: RippleButton {
                                id: pl
                                required property var modelData
                                width: listaPl.width
                                implicitHeight: 56
                                buttonRadius: Appearance.rounding.normal
                                colBackground: SpotifyState.contexto === modelData.uri ? Appearance.colors.colSecondaryContainer : "transparent"
                                colBackgroundHover: Appearance.colors.colLayer1Hover
                                onClicked: SpotifyState.abrirPlaylist(modelData)
                                contentItem: RowLayout {
                                    spacing: 10
                                    Portada { fuente: pl.modelData.imagen; lado: 44; simbolo: pl.modelData.id === "gusta" ? "favorite" : "music_note" }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: pl.modelData.nombre
                                                     color: SpotifyState.contexto === pl.modelData.uri ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer1 }
                                        StyledText { text: pl.modelData.total + " canciones" + (pl.modelData.editable ? "" : " · solo ver")
                                                     font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
                                    }
                                    Boton { simbolo: "play_arrow"; ayuda: "Reproducir"; onClicked: SpotifyState.reproducir(pl.modelData.uri) }
                                }
                            }
                            StyledText { visible: listaPl.count === 0; anchors.centerIn: parent
                                         text: SpotifyState.cargando ? "Cargando…" : "Sin playlists"; color: Appearance.colors.colSubtext }
                        }
                    }
                    ColumnLayout {
                        anchors.fill: parent
                        visible: SpotifyState.plAbierta !== null
                        spacing: 6
                        RowLayout {
                            spacing: 8
                            Boton { simbolo: "arrow_back"; ayuda: "Volver"; onClicked: SpotifyState.plAbierta = null }
                            Portada { fuente: SpotifyState.plAbierta?.imagen ?? ""; lado: 36; simbolo: SpotifyState.plAbierta?.id === "gusta" ? "favorite" : "music_note" }
                            StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: SpotifyState.plAbierta?.nombre ?? ""
                                         color: Appearance.colors.colOnLayer0 }
                            Boton { simbolo: "play_arrow"; activo: true; ayuda: "Reproducir la playlist"
                                    onClicked: SpotifyState.reproducir(SpotifyState.plAbierta.uri) }
                        }
                        StyledListView {
                            id: listaCanciones
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            spacing: 2
                            model: SpotifyState.plAbierta?.canciones ?? []
                            delegate: FilaCancion {
                                required property var modelData
                                width: listaCanciones.width
                                c: modelData
                                pl: SpotifyState.plAbierta?.editable ? SpotifyState.plAbierta : null
                                ctx: SpotifyState.plAbierta?.uri ?? ""
                                actual: (root.j?.trackTitle ?? "") === modelData.titulo
                                onTocar: SpotifyState.reproducir(modelData.uri, SpotifyState.plAbierta.uri)
                            }
                            StyledText { visible: listaCanciones.count === 0; anchors.centerIn: parent
                                         text: SpotifyState.cargando ? "Cargando…" : "Playlist vacía"; color: Appearance.colors.colSubtext }
                        }
                    }
                }

                // ======== Buscar
                ColumnLayout {
                    spacing: 6
                    ToolbarTextField {
                        id: campo
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        implicitHeight: 38
                        placeholderText: "Canción, artista o playlist"
                        colBackground: Appearance.colors.colLayer1
                        onTextChanged: espera.restart()
                        onAccepted: SpotifyState.buscar(text)
                        Keys.onEscapePressed: { text = ""; focus = false }
                        Timer { id: espera; interval: 450; onTriggered: SpotifyState.buscar(campo.text) }
                    }
                    StyledListView {
                        id: listaBusqueda
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 2
                        model: SpotifyState.resultados.canciones.map(c => ({ c: c, pl: null }))
                               .concat(SpotifyState.resultados.playlists.map(p => ({ c: null, pl: p })))
                        delegate: Loader {
                            id: res
                            required property var modelData
                            width: listaBusqueda.width
                            sourceComponent: modelData.c ? resCancion : resPlaylist
                            Component {
                                id: resCancion
                                FilaCancion { c: res.modelData.c; onTocar: SpotifyState.reproducir(res.modelData.c.uri) }
                            }
                            Component {
                                id: resPlaylist
                                RippleButton {
                                    implicitHeight: 52
                                    buttonRadius: Appearance.rounding.normal
                                    colBackground: "transparent"
                                    colBackgroundHover: Appearance.colors.colLayer1Hover
                                    onClicked: { SpotifyState.vista = "playlists"; SpotifyState.abrirPlaylist(res.modelData.pl) }
                                    contentItem: RowLayout {
                                        spacing: 10
                                        Portada { fuente: res.modelData.pl.imagen; lado: 40 }
                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            spacing: 0
                                            StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: res.modelData.pl.nombre; color: Appearance.colors.colOnLayer1 }
                                            StyledText { text: "Playlist · " + res.modelData.pl.total + " canciones"
                                                         font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
                                        }
                                        Boton { simbolo: "play_arrow"; onClicked: SpotifyState.reproducir(res.modelData.pl.uri) }
                                    }
                                }
                            }
                        }
                        StyledText {
                            visible: listaBusqueda.count === 0
                            anchors.centerIn: parent
                            text: SpotifyState.cargando ? "Buscando…" : campo.text ? "Sin resultados" : "Escribe para buscar en Spotify"
                            color: Appearance.colors.colSubtext
                        }
                    }
                }
            }

            // ---------------- Menú de acciones de una canción (encima de la vista; mismo tamaño)
            Rectangle {
                id: menu
                visible: false
                anchors.fill: parent
                radius: Appearance.rounding.normal
                color: Appearance.m3colors.m3surfaceContainerHigh      // opaco: tapa la vista de abajo
                MouseArea { anchors.fill: parent }
                ColumnLayout {
                    anchors { fill: parent; margins: 12 }
                    spacing: 4
                    RowLayout {
                        spacing: 10
                        Portada { fuente: root.elegida?.imagen ?? ""; lado: 48 }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: root.elegida?.titulo ?? ""; color: Appearance.colors.colOnLayer1 }
                            StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: root.elegida?.artista ?? ""
                                         font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
                        }
                        Boton { simbolo: "close"; onClicked: menu.visible = false }
                    }
                    Repeater {
                        model: [
                            { s: "play_arrow", t: "Reproducir ahora", a: "play", v: true },
                            { s: "queue_music", t: "Agregar a la fila", a: "fila", v: true },
                            { s: "favorite", t: SpotifyState.gustaElegida?.uri === root.elegida?.uri && SpotifyState.gustaElegida?.gusta
                                                  ? "Quitar de Tus me gusta" : "Guardar en Tus me gusta", a: "gusta", v: true },
                            { s: "playlist_add", t: "Agregar a una playlist…", a: "playlist", v: true },
                            { s: "playlist_remove", t: "Quitar de «" + (root.desdePlaylist?.nombre ?? "") + "»", a: "quitar", v: root.desdePlaylist !== null }
                        ]
                        delegate: RippleButton {
                            id: op
                            required property var modelData
                            visible: modelData.v
                            Layout.fillWidth: true
                            implicitHeight: 44
                            buttonRadius: Appearance.rounding.normal
                            colBackground: "transparent"
                            colBackgroundHover: Appearance.colors.colLayer1Hover
                            onClicked: {
                                const c = root.elegida
                                if (modelData.a === "playlist") { menu.visible = false; selector.visible = true; if (!SpotifyState.playlists.length) SpotifyState.cargarPlaylists(); return }
                                if (modelData.a === "play") SpotifyState.reproducir(c.uri, root.contextoElegida)
                                else if (modelData.a === "fila") SpotifyState.encolar(c)
                                else if (modelData.a === "quitar") SpotifyState.quitar(root.desdePlaylist, c)
                                else if (modelData.a === "gusta")
                                    SpotifyState.alternarGusta(c.uri, SpotifyState.gustaElegida?.uri === c.uri && SpotifyState.gustaElegida.gusta)
                                menu.visible = false
                            }
                            contentItem: RowLayout {
                                spacing: 12
                                MaterialSymbol { text: op.modelData.s; iconSize: 20; color: op.modelData.a === "quitar" ? Appearance.m3colors.m3error : Appearance.colors.colOnLayer1 }
                                StyledText { Layout.fillWidth: true; text: op.modelData.t; elide: Text.ElideRight
                                             color: op.modelData.a === "quitar" ? Appearance.m3colors.m3error : Appearance.colors.colOnLayer1 }
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                }
            }

            // ---------------- Elegir playlist para agregar
            Rectangle {
                id: selector
                visible: false
                anchors.fill: parent
                radius: Appearance.rounding.normal
                color: Appearance.m3colors.m3surfaceContainerHigh      // opaco: tapa la vista de abajo
                MouseArea { anchors.fill: parent }
                ColumnLayout {
                    anchors { fill: parent; margins: 12 }
                    spacing: 6
                    RowLayout {
                        StyledText { Layout.fillWidth: true; elide: Text.ElideRight; color: Appearance.colors.colOnLayer1
                                     text: "Agregar «" + (root.elegida?.titulo ?? "") + "» a…" }
                        Boton { simbolo: "close"; onClicked: selector.visible = false }
                    }
                    StyledListView {
                        id: listaDestino
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: SpotifyState.playlists.filter(p => p.editable)
                        delegate: RippleButton {
                            id: dest
                            required property var modelData
                            width: listaDestino.width
                            implicitHeight: 48
                            buttonRadius: Appearance.rounding.normal
                            colBackground: "transparent"
                            colBackgroundHover: Appearance.colors.colLayer1Hover
                            onClicked: { SpotifyState.agregar(modelData, root.elegida); selector.visible = false }
                            contentItem: RowLayout {
                                spacing: 10
                                Portada { fuente: dest.modelData.imagen; lado: 36 }
                                StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: dest.modelData.nombre; color: Appearance.colors.colOnLayer1 }
                            }
                        }
                        StyledText { visible: listaDestino.count === 0; anchors.centerIn: parent
                                     text: SpotifyState.cargando ? "Cargando…" : "No tienes playlists propias"; color: Appearance.colors.colSubtext }
                    }
                }
            }
        }

        // Aviso breve / cargando (alto fijo: no mueve nada)
        Item {
            Layout.fillWidth: true
            implicitHeight: 18
            StyledText {
                anchors.centerIn: parent
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                elide: Text.ElideRight
                text: SpotifyState.mensaje || (SpotifyState.cargando ? "Sincronizando con Spotify…"
                      : SpotifyState.sesion && SpotifyState.usuario ? "Spotify · " + SpotifyState.usuario.nombre
                        + (SpotifyState.usuario.premium ? "" : " (sin Premium: la fila es solo de lectura)") : "")
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colSubtext
            }
        }
    }
}
