pragma ComponentBehavior: Bound

import qs.modules.ii.pozolphone
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

// Desplegable del globo: estado del celular, llamada, música, notificaciones, portapapeles y mensajes.
Item {
    id: root

    property bool shown: true
    readonly property bool busy: escribiendo || selector.visible
    property bool escribiendo: false        // algún campo de texto tiene el foco
    property string respondiendo: ""        // id de la notificación con el campo de respuesta abierto
    property string filtro: ""
    signal cerrar()

    implicitWidth: 420
    implicitHeight: columna.implicitHeight + 32
    width: implicitWidth
    height: implicitHeight

    readonly property var disp: PozolState.dispositivo
    readonly property string mensajeEstado: !PozolState.conectada ? "El servicio de PozolPhone no está corriendo"
        : !(PozolState.estado.kdeconnect ?? false) ? "KDE Connect no está corriendo"
        : !disp ? "Empareja el celular desde la app KDE Connect"
        : !disp.conectado ? "Desconectado: ¿está en la misma Wi-Fi?" : ""

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string ayuda
        property bool activo: false
        implicitWidth: 30; implicitHeight: 30
        buttonRadius: Appearance.rounding.full
        colBackground: activo ? Appearance.colors.colPrimary : "transparent"
        colBackgroundHover: activo ? Appearance.colors.colPrimaryHover : Appearance.colors.colLayer1Hover
        contentItem: MaterialSymbol {
            text: b.simbolo; iconSize: 18
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            color: b.activo ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1
        }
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
        toggled: PozolState.pestana === clave
        colBackground: Appearance.colors.colLayer1
        onClicked: PozolState.pestana = clave
        contentItem: RowLayout {
            spacing: 6
            Item { Layout.fillWidth: true }
            MaterialSymbol {
                text: p.simbolo; iconSize: 17
                color: p.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1
            }
            StyledText {
                text: p.texto
                font.pixelSize: Appearance.font.pixelSize.small
                color: p.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1
            }
            Item { Layout.fillWidth: true }
        }
    }
    component Vacio: ColumnLayout {
        property string simbolo
        property string texto
        anchors.centerIn: parent
        width: parent.width - 40
        spacing: 6
        MaterialSymbol {
            Layout.alignment: Qt.AlignHCenter
            text: parent.simbolo; iconSize: 36; color: Appearance.colors.colSubtext
        }
        StyledText {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
            text: parent.texto; color: Appearance.colors.colSubtext
        }
    }

    FileDialog {
        id: selector
        title: "Enviar al celular"
        fileMode: FileDialog.OpenFiles
        onAccepted: PozolState.enviar({ t: "enviar_archivos", rutas: selectedFiles.map(u => u.toString()) })
    }

    ColumnLayout {
        id: columna
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
        spacing: 10

        // Encabezado: nombre, batería, señal y acciones rápidas
        RowLayout {
            spacing: 10
            Rectangle {
                implicitWidth: 40; implicitHeight: 40; radius: 20
                color: Appearance.colors.colPrimaryContainer
                MaterialSymbol {
                    anchors.centerIn: parent
                    text: "smartphone"; iconSize: 22; fill: 1
                    color: Appearance.colors.colOnPrimaryContainer
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                StyledText {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    text: root.disp?.nombre ?? "PozolPhone"
                    font.pixelSize: Appearance.font.pixelSize.large
                    color: Appearance.colors.colOnLayer0
                }
                RowLayout {
                    spacing: 4
                    visible: root.mensajeEstado === ""
                    MaterialSymbol {
                        text: PozolState.iconoBateria(PozolState.bateria, PozolState.cargando)
                        iconSize: 16; color: PozolState.bateria >= 0 && PozolState.bateria < 20 && !PozolState.cargando
                                             ? Appearance.m3colors.m3error : Appearance.colors.colSubtext
                    }
                    StyledText {
                        text: PozolState.bateria >= 0 ? PozolState.bateria + "%" : "—"
                        font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colSubtext
                    }
                    MaterialSymbol {
                        Layout.leftMargin: 6
                        text: PozolState.iconoSenal(PozolState.estado.senal?.fuerza ?? -1)
                        iconSize: 16; color: Appearance.colors.colSubtext
                    }
                    StyledText {
                        text: PozolState.estado.senal?.tipo ?? ""
                        font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colSubtext
                    }
                }
                StyledText {
                    visible: root.mensajeEstado !== ""
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    text: root.mensajeEstado
                    font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colSubtext
                }
            }
            Boton {
                simbolo: "ring_volume"; ayuda: "Hacer sonar el celular"
                enabled: PozolState.enLinea
                onClicked: PozolState.enviar({ t: "sonar" })
            }
            Boton {
                simbolo: "upload_file"; ayuda: "Enviar archivos al celular (o arrástralos al globo)"
                enabled: PozolState.enLinea
                onClicked: selector.open()
            }
            Boton {
                simbolo: "open_in_new"; ayuda: "Abrir PozolPhone"
                onClicked: { PozolState.abrirApp(); root.cerrar() }
            }
        }

        // Llamada entrante
        Rectangle {
            visible: PozolState.llamada !== null
            Layout.fillWidth: true
            implicitHeight: 52
            radius: Appearance.rounding.normal
            color: Appearance.colors.colPrimary
            RowLayout {
                anchors { fill: parent; leftMargin: 14; rightMargin: 14 }
                MaterialSymbol { text: "call"; iconSize: 22; fill: 1; color: Appearance.m3colors.m3onPrimary }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    StyledText {
                        text: PozolState.llamada?.quien ?? ""
                        color: Appearance.m3colors.m3onPrimary; font.pixelSize: Appearance.font.pixelSize.normal
                    }
                    StyledText {
                        text: PozolState.llamada?.evento === "talking" ? "En llamada" : "Te está llamando"
                        color: Appearance.m3colors.m3onPrimary; font.pixelSize: Appearance.font.pixelSize.smaller
                    }
                }
            }
        }

        // Música del celular
        Rectangle {
            visible: PozolState.enLinea && (PozolState.musica?.titulo ?? "") !== ""
            Layout.fillWidth: true
            implicitHeight: 52
            radius: Appearance.rounding.normal
            color: Appearance.colors.colLayer1
            RowLayout {
                anchors { fill: parent; leftMargin: 8; rightMargin: 6 }
                spacing: 8
                Rectangle {
                    implicitWidth: 38; implicitHeight: 38; radius: Appearance.rounding.small
                    color: Appearance.colors.colSecondaryContainer
                    clip: true
                    Image {
                        id: portada
                        anchors.fill: parent
                        source: PozolState.musica?.portada ?? ""
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                    }
                    MaterialSymbol {
                        visible: portada.status !== Image.Ready
                        anchors.centerIn: parent
                        text: "music_note"; iconSize: 20; color: Appearance.colors.colOnSecondaryContainer
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    StyledText {
                        Layout.fillWidth: true; elide: Text.ElideRight
                        text: PozolState.musica?.titulo ?? ""
                        color: Appearance.colors.colOnLayer1
                    }
                    StyledText {
                        Layout.fillWidth: true; elide: Text.ElideRight
                        text: (PozolState.musica?.artista ?? "") + " · en el celular"
                        font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext
                    }
                }
                Boton { simbolo: "skip_previous"; onClicked: PozolState.enviar({ t: "musica", accion: "ant" }) }
                Boton {
                    simbolo: PozolState.musica?.sonando ? "pause" : "play_arrow"; activo: true
                    onClicked: PozolState.enviar({ t: "musica", accion: "pp" })
                }
                Boton { simbolo: "skip_next"; onClicked: PozolState.enviar({ t: "musica", accion: "sig" }) }
            }
        }

        RowLayout {
            spacing: 6
            Pestana {
                clave: "notificaciones"; simbolo: "notifications"
                texto: "Avisos" + (PozolState.notificaciones.length ? " " + PozolState.notificaciones.length : "")
            }
            Pestana { clave: "portapapeles"; simbolo: "content_paste"; texto: "Portapapeles" }
            Pestana { clave: "mensajes"; simbolo: "sms"; texto: "Mensajes" }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 330
            currentIndex: ["notificaciones", "portapapeles", "mensajes"].indexOf(PozolState.pestana)

            // ---------- Notificaciones
            Item {
                Vacio {
                    visible: lista.count === 0
                    simbolo: "notifications_off"
                    texto: PozolState.enLinea ? "Sin notificaciones del celular" : "Sin conexión con el celular"
                }
                StyledListView {
                    id: lista
                    anchors.fill: parent
                    clip: true
                    spacing: 6
                    model: PozolState.enLinea ? PozolState.notificaciones : []
                    delegate: Rectangle {
                        id: tarjeta
                        required property var modelData
                        width: lista.width
                        implicitHeight: contenido.implicitHeight + 16
                        radius: Appearance.rounding.normal
                        color: Appearance.colors.colLayer1
                        ColumnLayout {
                            id: contenido
                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
                            spacing: 4
                            RowLayout {
                                spacing: 8
                                Image {
                                    visible: tarjeta.modelData.icono !== ""
                                    source: tarjeta.modelData.icono ? PozolState.url(tarjeta.modelData.icono) : ""
                                    sourceSize { width: 28; height: 28 }
                                    Layout.preferredWidth: 28; Layout.preferredHeight: 28
                                }
                                MaterialSymbol {
                                    visible: tarjeta.modelData.icono === ""
                                    text: "notifications"; iconSize: 22; color: Appearance.colors.colPrimary
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    StyledText {
                                        Layout.fillWidth: true; elide: Text.ElideRight
                                        text: tarjeta.modelData.app
                                        font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext
                                    }
                                    StyledText {
                                        Layout.fillWidth: true; elide: Text.ElideRight
                                        text: tarjeta.modelData.titulo
                                        color: Appearance.colors.colOnLayer1
                                    }
                                }
                                Boton {
                                    visible: tarjeta.modelData.responder
                                    simbolo: "reply"; ayuda: "Responder"
                                    onClicked: root.respondiendo = root.respondiendo === tarjeta.modelData.id ? "" : tarjeta.modelData.id
                                }
                                Boton {
                                    visible: tarjeta.modelData.descartable
                                    simbolo: "close"; ayuda: "Descartar en el celular"
                                    onClicked: PozolState.enviar({ t: "notif_descartar", id: tarjeta.modelData.id })
                                }
                            }
                            StyledText {
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                                maximumLineCount: 4
                                elide: Text.ElideRight
                                text: tarjeta.modelData.texto
                                font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colOnLayer1
                            }
                            RowLayout {
                                visible: root.respondiendo === tarjeta.modelData.id
                                spacing: 6
                                ToolbarTextField {
                                    id: respuesta
                                    Layout.fillWidth: true
                                    Layout.fillHeight: false
                                    implicitHeight: 36
                                    placeholderText: "Responder a " + tarjeta.modelData.titulo
                                    colBackground: Appearance.colors.colLayer2
                                    onVisibleChanged: if (visible) forceActiveFocus()
                                    onActiveFocusChanged: root.escribiendo = activeFocus
                                    onAccepted: enviarRespuesta()
                                    Keys.onEscapePressed: root.respondiendo = ""
                                    function enviarRespuesta() {
                                        if (!text.trim()) return
                                        PozolState.enviar({ t: "notif_responder", id: tarjeta.modelData.id, texto: text.trim() })
                                        text = ""
                                        root.respondiendo = ""
                                    }
                                }
                                Boton { simbolo: "send"; activo: true; onClicked: respuesta.enviarRespuesta() }
                            }
                        }
                    }
                }
            }

            // ---------- Portapapeles (laptop 💻 y celular 📱)
            ColumnLayout {
                spacing: 6
                RowLayout {
                    spacing: 6
                    ToolbarTextField {
                        id: buscar
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        implicitHeight: 36
                        placeholderText: "Buscar en el historial"
                        colBackground: Appearance.colors.colLayer1
                        onTextChanged: root.filtro = text.toLowerCase()
                        onActiveFocusChanged: root.escribiendo = activeFocus
                        Keys.onEscapePressed: { text = ""; focus = false }
                    }
                    Boton {
                        simbolo: "phonelink_ring"; ayuda: "Traer lo copiado en el celular"
                        onClicked: PozolState.enviar({ t: "clip_pedir" })
                    }
                    Boton {
                        simbolo: "delete_sweep"; ayuda: "Borrar todo (menos lo fijado)"
                        onClicked: PozolState.enviar({ t: "clip_limpiar" })
                    }
                }
                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Vacio {
                        visible: clips.count === 0
                        simbolo: "content_paste_off"
                        texto: root.filtro ? "Nada coincide" : "Lo que copies en la laptop o en el celular aparece aquí"
                    }
                    StyledListView {
                        id: clips
                        anchors.fill: parent
                        clip: true
                        spacing: 4
                        model: PozolState.items.filter(i => !root.filtro || i.texto.toLowerCase().includes(root.filtro))
                        delegate: RippleButton {
                            id: clip
                            required property var modelData
                            width: clips.width
                            implicitHeight: Math.max(48, fila.implicitHeight + 12)
                            buttonRadius: Appearance.rounding.normal
                            colBackground: Appearance.colors.colLayer1
                            colBackgroundHover: Appearance.colors.colLayer1Hover
                            onClicked: { PozolState.enviar({ t: "clip_copiar", id: modelData.id }); copiado.restart() }
                            Timer { id: copiado; interval: 1200 }
                            contentItem: RowLayout {
                                id: fila
                                spacing: 8
                                MaterialSymbol {
                                    Layout.leftMargin: 4
                                    text: clip.modelData.origen === "celular" ? "smartphone" : "laptop"
                                    iconSize: 18; color: Appearance.colors.colPrimary
                                }
                                Image {
                                    visible: clip.modelData.tipo === "imagen"
                                    source: clip.modelData.tipo === "imagen" ? PozolState.url(clip.modelData.ruta) : ""
                                    sourceSize.height: 64
                                    Layout.preferredHeight: 40
                                    Layout.preferredWidth: 64
                                    fillMode: Image.PreserveAspectFit
                                    asynchronous: true
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 0
                                    StyledText {
                                        Layout.fillWidth: true
                                        text: copiado.running ? "Copiado ✓"
                                            : clip.modelData.tipo === "imagen" ? "Imagen" : clip.modelData.texto.trim()
                                        maximumLineCount: 2
                                        wrapMode: Text.WrapAnywhere
                                        elide: Text.ElideRight
                                        font.pixelSize: Appearance.font.pixelSize.small
                                        color: Appearance.colors.colOnLayer1
                                    }
                                    StyledText {
                                        text: (clip.modelData.origen === "celular" ? "Del celular · " : "") + PozolState.hace(clip.modelData.fecha)
                                        font.pixelSize: Appearance.font.pixelSize.smallest; color: Appearance.colors.colSubtext
                                    }
                                }
                                Boton {
                                    visible: clip.hovered || clip.modelData.fijo
                                    simbolo: "keep"; activo: clip.modelData.fijo
                                    ayuda: clip.modelData.fijo ? "Quitar de fijados" : "Fijar (no caduca)"
                                    onClicked: PozolState.enviar({ t: "clip_fijar", id: clip.modelData.id, fijo: !clip.modelData.fijo })
                                }
                                Boton {
                                    visible: clip.hovered && clip.modelData.tipo === "texto"
                                    simbolo: "send_to_mobile"; ayuda: "Mandar al celular"
                                    onClicked: PozolState.enviar({ t: "clip_copiar", id: clip.modelData.id, al_celular: true })
                                }
                                Boton {
                                    visible: clip.hovered
                                    simbolo: "close"; ayuda: "Borrar"
                                    onClicked: PozolState.enviar({ t: "clip_borrar", id: clip.modelData.id })
                                }
                            }
                        }
                    }
                }
            }

            // ---------- Mensajes (SMS)
            Item {
                Vacio {
                    visible: hilos.count === 0
                    simbolo: "sms"
                    texto: PozolState.enLinea ? "Sin mensajes (o falta el permiso de SMS en KDE Connect)" : "Sin conexión con el celular"
                }
                StyledListView {
                    id: hilos
                    anchors.fill: parent
                    clip: true
                    spacing: 4
                    model: PozolState.hilos
                    delegate: RippleButton {
                        id: hilo
                        required property var modelData
                        width: hilos.width
                        implicitHeight: 54
                        buttonRadius: Appearance.rounding.normal
                        colBackground: Appearance.colors.colLayer1
                        colBackgroundHover: Appearance.colors.colLayer1Hover
                        onClicked: { PozolState.abrirHilo(modelData.hilo); root.cerrar() }
                        contentItem: RowLayout {
                            spacing: 10
                            Rectangle {
                                Layout.leftMargin: 4
                                implicitWidth: 36; implicitHeight: 36; radius: 18
                                color: Appearance.colors.colSecondaryContainer
                                StyledText {
                                    anchors.centerIn: parent
                                    text: /^[+\d]/.test(hilo.modelData.nombre) ? "#" : hilo.modelData.nombre.charAt(0).toUpperCase()
                                    color: Appearance.colors.colOnSecondaryContainer
                                }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 0
                                RowLayout {
                                    StyledText {
                                        Layout.fillWidth: true; elide: Text.ElideRight
                                        text: hilo.modelData.nombre
                                        font.weight: hilo.modelData.leido ? Font.Normal : Font.Bold
                                        color: Appearance.colors.colOnLayer1
                                    }
                                    StyledText {
                                        text: PozolState.hace(hilo.modelData.fecha / 1000)
                                        font.pixelSize: Appearance.font.pixelSize.smallest; color: Appearance.colors.colSubtext
                                    }
                                }
                                StyledText {
                                    Layout.fillWidth: true; elide: Text.ElideRight
                                    text: (hilo.modelData.enviado ? "Tú: " : "") + hilo.modelData.texto
                                    font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colSubtext
                                }
                            }
                        }
                    }
                }
            }
        }

        // Aviso breve (archivo enviado, copiado desde el celular, errores)
        StyledText {
            id: avisoTexto
            Layout.fillWidth: true
            visible: avisoReloj.running
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
            font.pixelSize: Appearance.font.pixelSize.small
            color: Appearance.colors.colSubtext
            Connections {
                target: PozolState
                function onAvisado() { avisoTexto.text = PozolState.aviso.texto; avisoReloj.restart() }
            }
            Timer { id: avisoReloj; interval: 4000 }
        }
    }
}
