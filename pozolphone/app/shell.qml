//@ pragma UseQApplication
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

// PozolPhone: app aparte (qs -c pozolphone). Habla con el servicio pozolphone.py por su socket.
// Pestañas: Mensajes (SMS), Fotos, Archivos, Portapapeles, Pantalla (scrcpy) y Panel (QR, segunda pantalla).
// Colores del tema de end-4 en vivo (colors.json). Al cerrar la ventana la app termina; el servicio sigue.
ShellRoot {
    id: root

    readonly property string home: Quickshell.env("HOME")
    readonly property string iconos: "Material Symbols Rounded"

    // ---------------------------------------------------------------- colores de end-4 (en vivo)
    property var c: ({})
    function col(n, d) { return c[n] ?? d }
    readonly property color fondo: col("surface_container_low", "#f4f3fa")
    readonly property color capa: col("surface_container", "#eeedf4")
    readonly property color capa2: col("surface_container_high", "#e8e7ef")
    readonly property color texto: col("on_surface", "#1a1b21")
    readonly property color sutil: col("on_surface_variant", "#45464f")
    readonly property color primario: col("primary", "#4a5c92")
    readonly property color sobrePrimario: col("on_primary", "#ffffff")
    readonly property color contPrimario: col("primary_container", "#dbe1ff")
    readonly property color sobreContPrimario: col("on_primary_container", "#00174b")
    readonly property color secundario: col("secondary_container", "#dce2f9")
    readonly property color sobreSecundario: col("on_secondary_container", "#141b2c")
    readonly property color rojo: col("error", "#ba1a1a")
    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || root.home + "/.local/state") + "/quickshell/user/generated/colors.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.c = JSON.parse(text()) } catch (e) {} }
    }

    // ---------------------------------------------------------------- servicio
    property var estado: ({})
    property var items: []
    property var hilos: []
    property int hiloAbierto: -1
    property var mensajes: []
    property var fotos: []
    property var carpetasFotos: []           // [{clave, nombre, n, visible}]
    property var visor: null                 // foto abierta en el visor: {ruta, imagen, nombre, fecha, peso, mini}
    readonly property var esImagen: /\.(jpe?g|png|webp|heic|heif|gif|bmp)$/i
    function abrirFoto(ruta, mini) { visor = { ruta: ruta, mini: mini ?? "", imagen: "" }; enviar({ t: "ver", ruta: ruta }) }
    property bool cargandoFotos: false
    property var archivos: ({ ruta: "", raiz: "", entradas: [] })
    property bool cargandoArchivos: false
    property string aviso: ""
    property bool avisoError: false
    property int pestana: 0
    property string filtro: ""
    readonly property var disp: estado.dispositivo ?? null
    readonly property bool enLinea: socket.connected && (disp?.conectado ?? false)

    function enviar(o) { if (socket.connected) { socket.write(JSON.stringify(o) + "\n"); socket.flush() } }
    function url(ruta) { return ruta ? "file://" + ruta.split("/").map(encodeURIComponent).join("/") : "" }
    function avisar(t, e) { aviso = t; avisoError = !!e; olvidar.restart() }
    function hora(ms) {
        const d = new Date(ms), hoy = new Date()
        return d.toDateString() === hoy.toDateString() ? Qt.formatTime(d, "HH:mm") : Qt.formatDateTime(d, "dd/MM HH:mm")
    }
    function tam(b) { return b < 1024 ? b + " B" : b < 1048576 ? (b / 1024).toFixed(0) + " KB" : (b / 1048576).toFixed(1) + " MB" }
    function abrirHilo(h) { hiloAbierto = h; mensajes = []; pestana = 0; enviar({ t: "sms_abrir", hilo: h }) }
    function recibir(linea) {
        let m
        try { m = JSON.parse(linea) } catch (e) { return }
        switch (m.t) {
        case "estado": delete m.t; estado = m; break
        case "portapapeles": items = m.items; break
        case "sms_hilos": hilos = m.hilos; break
        case "sms_hilo": if (m.hilo === hiloAbierto) mensajes = m.mensajes; break
        case "ver": if (visor && visor.ruta === m.ruta) visor = Object.assign({}, visor, m); break
        case "fotos": fotos = m.fotos; carpetasFotos = m.carpetas ?? []; cargandoFotos = false; break
        case "archivos": archivos = m; cargandoArchivos = false; break
        case "aviso": if (m.simbolo === "error" && visor && !visor.imagen) visor = null
                      avisar(m.texto, m.simbolo === "error"); cargandoFotos = cargandoArchivos = false; break
        }
    }
    Socket {
        id: socket
        path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/pozolphone.sock"
        connected: true
        parser: SplitParser { onRead: data => root.recibir(data) }
        onConnectedChanged: if (connected && root.hiloAbierto >= 0) root.enviar({ t: "sms_abrir", hilo: root.hiloAbierto })
    }
    Timer { running: !socket.connected; interval: 2000; repeat: true; onTriggered: socket.connected = true }
    Timer { id: olvidar; interval: 6000; onTriggered: root.aviso = "" }
    Timer {         // fotos: la última captura del celular aparece sola
        running: root.pestana === 1 && root.enLinea && ventana.visible
        interval: 20000; repeat: true
        onTriggered: root.enviar({ t: "fotos" })
    }

    IpcHandler {
        target: "pozol"
        function abrir(): void { ventana.visible = true }
        function hilo(id: int): void { ventana.visible = true; root.abrirHilo(id) }
        function portapapeles(): void { ventana.visible = true; root.pestana = 3 }
    }

    // ---------------------------------------------------------------- piezas
    component Simbolo: Text {
        font.family: root.iconos
        font.pixelSize: 20
        color: root.texto
    }
    component Boton: Rectangle {
        id: b
        property string simbolo
        property string texto
        property bool activo: false
        property bool plano: false
        signal clicked
        implicitHeight: 36
        implicitWidth: texto ? fila.implicitWidth + 26 : 36
        radius: height / 2
        color: activo ? root.primario : plano ? (zona.containsMouse ? root.capa2 : "transparent")
                                             : (zona.containsMouse ? Qt.darker(root.secundario, 1.06) : root.secundario)
        opacity: enabled ? 1 : 0.45
        RowLayout {
            id: fila
            anchors.centerIn: parent
            spacing: 6
            Simbolo { visible: b.simbolo !== ""; text: b.simbolo; font.pixelSize: 18; color: b.activo ? root.sobrePrimario : root.sobreSecundario }
            Text { visible: b.texto !== ""; text: b.texto; font.pixelSize: 13; color: b.activo ? root.sobrePrimario : root.sobreSecundario }
        }
        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (b.enabled) b.clicked() }
    }
    component Campo: TextField {
        implicitHeight: 38
        color: root.texto
        placeholderTextColor: root.sutil
        background: Rectangle { radius: 19; color: root.capa2 }
        leftPadding: 14; rightPadding: 14
        font.pixelSize: 14
    }
    component Vacio: ColumnLayout {
        property string simbolo
        property string texto
        anchors.centerIn: parent
        width: Math.min(parent.width - 40, 420)
        spacing: 8
        Simbolo { Layout.alignment: Qt.AlignHCenter; text: parent.simbolo; font.pixelSize: 44; color: root.sutil }
        Text { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; text: parent.texto; color: root.sutil; font.pixelSize: 14 }
    }
    component Titulo: Text { font.pixelSize: 20; color: root.texto }
    component Parrafo: Text { Layout.fillWidth: true; Layout.preferredWidth: 200; wrapMode: Text.Wrap; color: root.sutil; font.pixelSize: 13 }

    // ---------------------------------------------------------------- ventana
    FloatingWindow {
        id: ventana
        title: "PozolPhone"
        implicitWidth: 1120
        implicitHeight: 720
        color: root.fondo
        visible: true
        onVisibleChanged: if (!visible) Qt.quit()

        DropArea {           // archivos soltados en cualquier parte → al celular
            anchors.fill: parent
            keys: ["text/uri-list"]
            onDropped: drop => {
                const r = drop.urls.map(u => u.toString()).filter(u => u.startsWith("file://"))
                if (r.length) root.enviar({ t: "enviar_archivos", rutas: r })
                drop.accept()
            }
        }

        RowLayout {
            anchors.fill: parent
            spacing: 0

            // ---------------- barra lateral
            Rectangle {
                Layout.fillHeight: true
                implicitWidth: 220
                color: root.capa
                ColumnLayout {
                    anchors { fill: parent; margins: 14 }
                    spacing: 6
                    RowLayout {
                        spacing: 10
                        Layout.bottomMargin: 10
                        Rectangle {
                            implicitWidth: 44; implicitHeight: 44; radius: 22
                            color: root.contPrimario
                            Simbolo { anchors.centerIn: parent; text: "language"; font.pixelSize: 26; color: root.sobreContPrimario }
                        }
                        ColumnLayout {
                            spacing: 0
                            Text { text: "PozolPhone"; font.pixelSize: 17; font.weight: Font.DemiBold; color: root.texto }
                            Text {
                                Layout.maximumWidth: 140
                                elide: Text.ElideRight
                                text: !socket.connected ? "Servicio apagado" : !root.disp ? "Sin celular" :
                                      root.disp.nombre + (root.disp.conectado ? " · " + (root.estado.bateria?.carga ?? "?") + "%" : " · desconectado")
                                font.pixelSize: 12; color: root.sutil
                            }
                        }
                    }
                    Repeater {
                        model: [["sms", "Mensajes"], ["photo_library", "Fotos"], ["folder_open", "Archivos"],
                                ["content_paste", "Portapapeles"], ["screen_share", "Pantalla"], ["monitoring", "Panel y monitor"]]
                        delegate: Rectangle {
                            id: nav
                            required property var modelData
                            required property int index
                            Layout.fillWidth: true
                            implicitHeight: 42
                            radius: 21
                            color: root.pestana === index ? root.secundario : zonaNav.containsMouse ? root.capa2 : "transparent"
                            RowLayout {
                                anchors { fill: parent; leftMargin: 14 }
                                spacing: 12
                                Simbolo { text: nav.modelData[0]; color: root.pestana === nav.index ? root.sobreSecundario : root.sutil }
                                Text { Layout.fillWidth: true; text: nav.modelData[1]; font.pixelSize: 14
                                       color: root.pestana === nav.index ? root.sobreSecundario : root.texto }
                            }
                            MouseArea {
                                id: zonaNav
                                anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    root.pestana = nav.index
                                    if (nav.index === 1 && !root.fotos.length) { root.cargandoFotos = true; root.enviar({ t: "fotos" }) }
                                    if (nav.index === 2 && !root.archivos.entradas.length) { root.cargandoArchivos = true; root.enviar({ t: "archivos", ruta: "" }) }
                                }
                            }
                        }
                    }
                    Item { Layout.fillHeight: true }
                    Boton { Layout.fillWidth: true; simbolo: "ring_volume"; texto: "Hacer sonar"; enabled: root.enLinea; onClicked: root.enviar({ t: "sonar" }) }
                    Text {
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        text: "Suelta archivos en esta ventana para mandarlos al celular."
                        font.pixelSize: 11; color: root.sutil
                    }
                }
            }

            // ---------------- contenido
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 16
                spacing: 10

                StackLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    currentIndex: root.pestana

                    // ======== Mensajes
                    RowLayout {
                        spacing: 12
                        ColumnLayout {
                            Layout.preferredWidth: 320
                            Layout.maximumWidth: 320
                            Layout.fillWidth: false
                            Layout.fillHeight: true
                            spacing: 8
                            RowLayout {
                                Titulo { Layout.fillWidth: true; text: "Mensajes" }
                                Boton { simbolo: "refresh"; plano: true; onClicked: root.enviar({ t: "sms_hilos" }) }
                                Boton { simbolo: "edit_square"; texto: "Nuevo"; onClicked: { root.hiloAbierto = -2; root.mensajes = [] } }
                            }
                            ListView {
                                id: listaHilos
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                spacing: 4
                                model: root.hilos
                                ScrollBar.vertical: ScrollBar {}
                                delegate: Rectangle {
                                    id: h
                                    required property var modelData
                                    width: listaHilos.width
                                    implicitHeight: 62
                                    radius: 14
                                    color: root.hiloAbierto === modelData.hilo ? root.secundario : zonaH.containsMouse ? root.capa2 : root.capa
                                    RowLayout {
                                        anchors { fill: parent; leftMargin: 10; rightMargin: 10 }
                                        spacing: 10
                                        Rectangle {
                                            implicitWidth: 40; implicitHeight: 40; radius: 20
                                            color: root.contPrimario
                                            Text { anchors.centerIn: parent; color: root.sobreContPrimario; font.pixelSize: 16
                                                   text: /^[+\d]/.test(h.modelData.nombre) ? "#" : h.modelData.nombre.charAt(0).toUpperCase() }
                                        }
                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            spacing: 2
                                            RowLayout {
                                                Text { Layout.fillWidth: true; elide: Text.ElideRight; text: h.modelData.nombre; color: root.texto
                                                       font.pixelSize: 14; font.weight: h.modelData.leido ? Font.Normal : Font.Bold }
                                                Text { text: root.hora(h.modelData.fecha); font.pixelSize: 11; color: root.sutil }
                                            }
                                            Text { Layout.fillWidth: true; elide: Text.ElideRight; font.pixelSize: 12; color: root.sutil
                                                   text: (h.modelData.enviado ? "Tú: " : "") + h.modelData.texto }
                                        }
                                    }
                                    MouseArea { id: zonaH; anchors.fill: parent; hoverEnabled: true; onClicked: root.abrirHilo(h.modelData.hilo) }
                                }
                                Vacio { visible: listaHilos.count === 0; simbolo: "sms"
                                        texto: root.enLinea ? "Sin mensajes. Revisa el permiso de SMS de KDE Connect en el celular." : "Celular desconectado" }
                            }
                        }
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            radius: 18
                            color: root.capa
                            Vacio { visible: root.hiloAbierto === -1; simbolo: "forum"; texto: "Elige una conversación" }
                            ColumnLayout {
                                visible: root.hiloAbierto !== -1
                                anchors { fill: parent; margins: 14 }
                                spacing: 10
                                Text {
                                    visible: root.hiloAbierto >= 0
                                    font.pixelSize: 17; color: root.texto
                                    text: root.hilos.find(x => x.hilo === root.hiloAbierto)?.nombre ?? ""
                                }
                                RowLayout {
                                    visible: root.hiloAbierto === -2
                                    Text { text: "Para:"; color: root.sutil; font.pixelSize: 14 }
                                    Campo { id: para; Layout.fillWidth: true; placeholderText: "Número (con lada, p. ej. +52 81 1234 5678)"
                                            inputMethodHints: Qt.ImhDialableCharactersOnly }
                                }
                                ListView {
                                    id: conversacion
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    clip: true
                                    spacing: 6
                                    model: root.mensajes
                                    onCountChanged: Qt.callLater(positionViewAtEnd)
                                    ScrollBar.vertical: ScrollBar {}
                                    delegate: Item {
                                        id: msj
                                        required property var modelData
                                        width: conversacion.width
                                        implicitHeight: burbuja.height + 18
                                        Rectangle {
                                            id: burbuja
                                            anchors.right: msj.modelData.enviado ? parent.right : undefined
                                            anchors.left: msj.modelData.enviado ? undefined : parent.left
                                            width: Math.min(cuerpo.implicitWidth + 24, conversacion.width * 0.72)
                                            height: cuerpo.implicitHeight + 16
                                            radius: 16
                                            color: msj.modelData.enviado ? root.primario : root.capa2
                                            TextEdit {
                                                id: cuerpo
                                                anchors { fill: parent; margins: 8; leftMargin: 12; rightMargin: 12 }
                                                text: msj.modelData.texto
                                                readOnly: true
                                                selectByMouse: true
                                                wrapMode: Text.Wrap
                                                font.pixelSize: 14
                                                color: msj.modelData.enviado ? root.sobrePrimario : root.texto
                                            }
                                        }
                                        Text {
                                            anchors.top: burbuja.bottom
                                            anchors.right: msj.modelData.enviado ? parent.right : undefined
                                            anchors.left: msj.modelData.enviado ? undefined : parent.left
                                            anchors.margins: 4
                                            text: root.hora(msj.modelData.fecha)
                                            font.pixelSize: 10; color: root.sutil
                                        }
                                    }
                                }
                                RowLayout {
                                    spacing: 8
                                    Campo {
                                        id: redactar
                                        Layout.fillWidth: true
                                        placeholderText: "Escribe un mensaje (SMS)"
                                        onAccepted: mandar.clicked()
                                    }
                                    Boton {
                                        id: mandar
                                        simbolo: "send"; activo: true
                                        enabled: root.enLinea && redactar.text.trim() !== ""
                                        onClicked: {
                                            const t = redactar.text.trim()
                                            if (!t) return
                                            if (root.hiloAbierto === -2) {
                                                if (!para.text.trim()) return
                                                root.enviar({ t: "sms_nuevo", numero: para.text, texto: t })
                                                root.hiloAbierto = -1
                                            } else root.enviar({ t: "sms_responder", hilo: root.hiloAbierto, texto: t })
                                            redactar.text = ""
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // ======== Fotos
                    ColumnLayout {
                        spacing: 8
                        RowLayout {
                            Titulo { Layout.fillWidth: true; text: "Fotos recientes del celular" }
                            Boton { simbolo: "refresh"; texto: "Actualizar"; enabled: root.enLinea
                                    onClicked: { root.cargandoFotos = true; root.enviar({ t: "fotos" }) } }
                        }
                        Parrafo { text: "Elige qué carpetas mostrar. Arrastra una foto al escritorio o a otra app; doble clic la abre." }
                        Flow {          // carpetas de DCIM y Pictures: clic para mostrar u ocultar
                            Layout.fillWidth: true
                            visible: root.carpetasFotos.length > 0
                            spacing: 6
                            Repeater {
                                model: root.carpetasFotos
                                delegate: Boton {
                                    required property var modelData
                                    activo: modelData.visible
                                    simbolo: modelData.visible ? "check" : "visibility_off"
                                    texto: modelData.nombre + " · " + modelData.n
                                    onClicked: {
                                        // Al instante en la vista (el servicio guarda el cambio y vuelve a leer las fotos)
                                        const clave = modelData.clave, visible = !modelData.visible
                                        root.carpetasFotos = root.carpetasFotos.map(c => c.clave === clave
                                            ? Object.assign({}, c, { visible: visible }) : c)
                                        if (!visible) root.fotos = root.fotos.filter(f => f.carpeta !== clave)
                                        root.cargandoFotos = true
                                        root.enviar({ t: "fotos_carpeta", clave: clave, visible: visible })
                                    }
                                }
                            }
                        }
                        GridView {
                            id: rejilla
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            cellWidth: width / Math.max(1, Math.floor(width / 170))
                            cellHeight: cellWidth
                            model: root.fotos
                            ScrollBar.vertical: ScrollBar {}
                            delegate: Item {
                                id: foto
                                required property var modelData
                                width: rejilla.cellWidth; height: rejilla.cellHeight
                                Rectangle {
                                    id: marco
                                    anchors { fill: parent; margins: 4 }
                                    radius: 12; clip: true
                                    color: root.capa
                                    Image {
                                        anchors.fill: parent
                                        source: root.url(foto.modelData.mini)
                                        sourceSize { width: 320; height: 320 }
                                        fillMode: Image.PreserveAspectCrop
                                        asynchronous: true
                                    }
                                    Rectangle {
                                        visible: foto.modelData.tipo === "captura"
                                        anchors { left: parent.left; top: parent.top; margins: 6 }
                                        width: 26; height: 26; radius: 13; color: "#99000000"
                                        Simbolo { anchors.centerIn: parent; text: "screenshot"; font.pixelSize: 16; color: "white" }
                                    }
                                    Boton {
                                        anchors { right: parent.right; bottom: parent.bottom; margins: 6 }
                                        simbolo: "download"
                                        onClicked: root.enviar({ t: "traer", ruta: foto.modelData.ruta })
                                    }
                                    Drag.active: zonaFoto.drag.active
                                    Drag.dragType: Drag.Automatic
                                    Drag.supportedActions: Qt.CopyAction
                                    Drag.mimeData: ({ "text/uri-list": root.url(foto.modelData.ruta) })
                                }
                                MouseArea {
                                    id: zonaFoto
                                    anchors.fill: parent
                                    anchors.bottomMargin: 46
                                    hoverEnabled: true
                                    drag.target: marco
                                    onDoubleClicked: root.abrirFoto(foto.modelData.ruta, foto.modelData.mini)
                                    onReleased: { marco.x = 4; marco.y = 4 }
                                }
                            }
                            Vacio { visible: rejilla.count === 0; simbolo: root.cargandoFotos ? "hourglass_top" : "photo_library"
                                    texto: root.cargandoFotos ? "Abriendo las fotos del celular…" : root.enLinea
                                           ? "Pulsa «Actualizar». Antes, en el celular: KDE Connect → tu laptop → ⋮ → Ajustes de plugins → «Exponer el sistema de archivos» activado (Android pide «Acceso a todos los archivos»)."
                                           : "Celular desconectado" }
                        }
                    }

                    // ======== Archivos
                    ColumnLayout {
                        spacing: 8
                        RowLayout {
                            Titulo { text: "Archivos del celular" }
                            Item { Layout.fillWidth: true }
                            Boton { simbolo: "arrow_upward"; plano: true; enabled: root.archivos.ruta !== ""
                                    onClicked: root.enviar({ t: "archivos", ruta: root.archivos.ruta.split("/").slice(0, -1).join("/") }) }
                            Boton { simbolo: "home"; plano: true; onClicked: root.enviar({ t: "archivos", ruta: "" }) }
                            Boton { simbolo: "refresh"; plano: true; enabled: root.enLinea
                                    onClicked: { root.cargandoArchivos = true; root.enviar({ t: "archivos", ruta: root.archivos.ruta }) } }
                        }
                        Text { text: "/" + root.archivos.ruta; color: root.sutil; font.pixelSize: 13; elide: Text.ElideMiddle; Layout.fillWidth: true }
                        ListView {
                            id: listaArchivos
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            model: root.archivos.entradas
                            ScrollBar.vertical: ScrollBar {}
                            delegate: Rectangle {
                                id: ar
                                required property var modelData
                                width: listaArchivos.width
                                implicitHeight: 44
                                radius: 10
                                color: zonaAr.containsMouse ? root.capa2 : "transparent"
                                readonly property string completa: root.archivos.raiz + "/" + modelData.ruta
                                RowLayout {
                                    anchors { fill: parent; leftMargin: 10; rightMargin: 6 }
                                    spacing: 10
                                    Simbolo { text: ar.modelData.carpeta ? "folder" : "draft"; color: ar.modelData.carpeta ? root.primario : root.sutil }
                                    Text { Layout.fillWidth: true; elide: Text.ElideMiddle; text: ar.modelData.nombre; color: root.texto; font.pixelSize: 14 }
                                    Text { visible: !ar.modelData.carpeta; text: root.tam(ar.modelData.tam); color: root.sutil; font.pixelSize: 12 }
                                    Boton { visible: !ar.modelData.carpeta && zonaAr.containsMouse; simbolo: "download"; plano: true
                                            onClicked: root.enviar({ t: "traer", ruta: ar.modelData.ruta }) }
                                }
                                MouseArea {
                                    id: zonaAr
                                    anchors { fill: parent; rightMargin: 46 }
                                    hoverEnabled: true
                                    onDoubleClicked: ar.modelData.carpeta ? root.enviar({ t: "archivos", ruta: ar.modelData.ruta })
                                        : root.esImagen.test(ar.completa) ? root.abrirFoto(ar.completa)
                                        : Quickshell.execDetached(["xdg-open", ar.completa])
                                    onClicked: if (ar.modelData.carpeta) root.enviar({ t: "archivos", ruta: ar.modelData.ruta })
                                }
                            }
                            Vacio { visible: listaArchivos.count === 0; simbolo: root.cargandoArchivos ? "hourglass_top" : "folder_open"
                                    texto: root.cargandoArchivos ? "Abriendo el almacenamiento del celular…" : root.enLinea
                                           ? "Carpeta vacía o sin permiso de archivos en KDE Connect" : "Celular desconectado" }
                        }
                    }

                    // ======== Portapapeles
                    ColumnLayout {
                        spacing: 8
                        RowLayout {
                            Titulo { Layout.fillWidth: true; text: "Portapapeles (laptop y celular)" }
                            Boton { simbolo: "delete_sweep"; texto: "Borrar todo"; onClicked: root.enviar({ t: "clip_limpiar" }) }
                        }
                        Parrafo { text: "Lo que copias en la laptop llega solo al celular. Del celular a la laptop: toca «Enviar portapapeles» en la notificación de KDE Connect, compártelo con KDE Connect o pégalo en la página Panel. Atajo: Super+Alt+V." }
                        Campo { Layout.fillWidth: true; placeholderText: "Buscar"; onTextChanged: root.filtro = text.toLowerCase() }
                        ListView {
                            id: listaClips
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            spacing: 6
                            model: root.items.filter(i => !root.filtro || i.texto.toLowerCase().includes(root.filtro))
                            ScrollBar.vertical: ScrollBar {}
                            delegate: Rectangle {
                                id: cl
                                required property var modelData
                                width: listaClips.width
                                implicitHeight: Math.max(56, filaCl.implicitHeight + 16)
                                radius: 14
                                color: zonaCl.containsMouse ? root.capa2 : root.capa
                                MouseArea { id: zonaCl; anchors.fill: parent; hoverEnabled: true
                                            onClicked: { root.enviar({ t: "clip_copiar", id: cl.modelData.id }); root.avisar("Copiado", false) } }
                                RowLayout {
                                    id: filaCl
                                    anchors { fill: parent; leftMargin: 12; rightMargin: 8 }
                                    spacing: 10
                                    Simbolo { text: cl.modelData.origen === "celular" ? "smartphone" : "laptop"; color: root.primario }
                                    Image {
                                        visible: cl.modelData.tipo === "imagen"
                                        source: cl.modelData.tipo === "imagen" ? root.url(cl.modelData.ruta) : ""
                                        sourceSize.height: 120
                                        Layout.preferredHeight: 80; Layout.preferredWidth: 120
                                        fillMode: Image.PreserveAspectFit
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 2
                                        Text { Layout.fillWidth: true; text: cl.modelData.tipo === "imagen" ? "Imagen" : cl.modelData.texto.trim()
                                               maximumLineCount: 3; wrapMode: Text.WrapAnywhere; elide: Text.ElideRight; color: root.texto; font.pixelSize: 14 }
                                        Text { text: (cl.modelData.origen === "celular" ? "Del celular · " : "De la laptop · ") + new Date(cl.modelData.fecha * 1000).toLocaleString(Qt.locale(), "dd/MM HH:mm")
                                               font.pixelSize: 11; color: root.sutil }
                                    }
                                    Boton { simbolo: "keep"; plano: !cl.modelData.fijo; activo: cl.modelData.fijo
                                            onClicked: root.enviar({ t: "clip_fijar", id: cl.modelData.id, fijo: !cl.modelData.fijo }) }
                                    Boton { visible: cl.modelData.tipo === "texto"; simbolo: "send_to_mobile"; plano: true
                                            onClicked: root.enviar({ t: "clip_copiar", id: cl.modelData.id, al_celular: true }) }
                                    Boton { simbolo: "close"; plano: true; onClicked: root.enviar({ t: "clip_borrar", id: cl.modelData.id }) }
                                }
                            }
                            Vacio { visible: listaClips.count === 0; simbolo: "content_paste_off"; texto: "Nada copiado todavía" }
                        }
                    }

                    // ======== Pantalla (scrcpy)
                    Flickable {
                        id: flickpantallaCol
                        contentHeight: pantallaCol.implicitHeight
                        clip: true
                        ColumnLayout {
                            id: pantallaCol
                            width: flickpantallaCol.width
                            spacing: 10
                            Titulo { text: "Pantalla del celular" }
                            Parrafo { text: "Ves y controlas el celular con el mouse y el teclado (scrcpy, por Wi-Fi). Se abre en su propia ventana." }
                            Boton {
                                simbolo: root.estado.pantalla?.corriendo ? "check" : "screen_share"
                                texto: root.estado.pantalla?.corriendo ? "Pantalla abierta" : "Ver la pantalla del celular"
                                activo: true
                                onClicked: root.enviar({ t: "pantalla" })
                            }
                            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: root.capa2; Layout.topMargin: 8 }
                            Text { text: "Primera vez: emparejar la depuración inalámbrica"; font.pixelSize: 16; color: root.texto }
                            Parrafo { text: "En el celular: Ajustes → Sistema → Opciones de desarrollador → Depuración inalámbrica → «Vincular dispositivo con código». Escribe aquí la IP:puerto y el código que muestra." }
                            RowLayout {
                                spacing: 8
                                Campo { id: dirPar; Layout.preferredWidth: 240; placeholderText: (root.disp?.ip || "192.168.1.50") + ":37000" }
                                Campo { id: codigo; Layout.preferredWidth: 130; placeholderText: "Código"; inputMethodHints: Qt.ImhDigitsOnly }
                                Boton { simbolo: "link"; texto: "Emparejar"; enabled: dirPar.text && codigo.text
                                        onClicked: root.enviar({ t: "adb_emparejar", direccion: dirPar.text.trim(), codigo: codigo.text.trim() }) }
                            }
                            Parrafo { text: "Luego, la IP:puerto de la pantalla principal de «Depuración inalámbrica» (es otro puerto). Se recuerda para la próxima vez." }
                            RowLayout {
                                spacing: 8
                                Campo { id: dirCon; Layout.preferredWidth: 240; placeholderText: (root.disp?.ip || "192.168.1.50") + ":41000" }
                                Boton { simbolo: "cast_connected"; texto: "Conectar"; enabled: dirCon.text
                                        onClicked: root.enviar({ t: "adb_conectar", direccion: dirCon.text.trim() }) }
                            }
                        }
                    }

                    // ======== Panel y monitor
                    Flickable {
                        id: flickpanelCol
                        contentHeight: panelCol.implicitHeight
                        clip: true
                        ColumnLayout {
                            id: panelCol
                            width: flickpanelCol.width
                            spacing: 10
                            Titulo { text: "El celular como monitor" }
                            Parrafo { text: "Escanea el código con la cámara del celular (misma Wi-Fi). Abre la página Panel: temperaturas, uso de CPU, RAM y GPU, red, batería, procesos, botones táctiles y el portapapeles. En el navegador: menú → «Agregar a pantalla de inicio»." }
                            RowLayout {
                                spacing: 16
                                Rectangle {
                                    implicitWidth: 230; implicitHeight: 230; radius: 16
                                    color: "white"
                                    Image {
                                        anchors { fill: parent; margins: 8 }
                                        source: root.estado.panel?.activo ? root.url(root.estado.panel.qr) + "?" + root.estado.panel.url.slice(-8) : ""
                                        cache: false
                                        smooth: false
                                        fillMode: Image.PreserveAspectFit
                                    }
                                    Text { visible: !(root.estado.panel?.activo ?? false); anchors.centerIn: parent
                                           text: "Panel apagado\n(Ajustes → PozolPhone)"; horizontalAlignment: Text.AlignHCenter; color: "#444" }
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    Text { Layout.fillWidth: true; wrapMode: Text.WrapAnywhere; font.pixelSize: 13; color: root.sutil
                                           text: (root.estado.panel?.url ?? "").split("?")[0] }
                                    Parrafo { text: "El código es la llave: quien lo tenga puede ver el monitor y usar los botones desde tu red. Si lo compartiste por error, genera uno nuevo." }
                                    Boton { simbolo: "key"; texto: "Nuevo código"; onClicked: root.enviar({ t: "panel_token" }) }
                                    Parrafo { text: "Si el celular no abre la página: comando de firewall del instalador (puerto 8766)." }
                                }
                            }
                            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: root.capa2; Layout.topMargin: 8 }
                            Text { text: "Segunda pantalla (el celular como monitor extendido)"; font.pixelSize: 16; color: root.texto }
                            Parrafo { text: "Crea una pantalla virtual en Hyprland y la comparte por VNC cifrado. En el celular usa la app AVNC (Play Store): servidor = dirección, usuario y contraseña de abajo; es táctil. Arrastra ventanas hacia la nueva pantalla." }
                            RowLayout {
                                spacing: 10
                                Boton {
                                    simbolo: root.estado.segunda?.activa ? "stop_screen_share" : "add_to_queue"
                                    texto: root.estado.segunda?.activa ? "Quitar la segunda pantalla" : "Crear la segunda pantalla"
                                    activo: root.estado.segunda?.activa ?? false
                                    onClicked: root.enviar({ t: "segunda", activa: !(root.estado.segunda?.activa ?? false) })
                                }
                            }
                            GridLayout {
                                visible: root.estado.segunda?.activa ?? false
                                columns: 2; columnSpacing: 14; rowSpacing: 4
                                Text { text: "Dirección"; color: root.sutil } TextEdit { readOnly: true; selectByMouse: true; color: root.texto; text: root.estado.segunda?.direccion ?? "" }
                                Text { text: "Usuario"; color: root.sutil } TextEdit { readOnly: true; selectByMouse: true; color: root.texto; text: root.estado.segunda?.usuario ?? "" }
                                Text { text: "Contraseña"; color: root.sutil } TextEdit { readOnly: true; selectByMouse: true; color: root.texto; text: root.estado.segunda?.clave ?? "" }
                            }
                        }
                    }
                }

                // aviso
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 40
                    radius: 20
                    visible: root.aviso !== ""
                    color: root.avisoError ? root.rojo : root.secundario
                    Text { anchors.centerIn: parent; text: root.aviso; elide: Text.ElideRight; width: parent.width - 30
                           horizontalAlignment: Text.AlignHCenter; color: root.avisoError ? "white" : root.sobreSecundario; font.pixelSize: 13 }
                }
            }
        }

        // Visor de fotos del celular (doble clic en una foto). La copia ajustada vive en la caché, que se borra sola.
        Rectangle {
            anchors.fill: parent
            visible: root.visor !== null
            color: "#ee101010"
            focus: visible
            Keys.onEscapePressed: root.visor = null
            MouseArea { anchors.fill: parent; onClicked: root.visor = null }
            Image {                    // miniatura mientras llega la foto completa
                anchors { fill: parent; margins: 60 }
                visible: completa.status !== Image.Ready
                source: root.visor?.mini ? root.url(root.visor.mini) : ""
                fillMode: Image.PreserveAspectFit
                opacity: 0.6
            }
            Image {
                id: completa
                anchors { fill: parent; margins: 60 }
                source: root.visor?.imagen ? root.url(root.visor.imagen) : ""
                fillMode: Image.PreserveAspectFit
                asynchronous: true
                autoTransform: true
            }
            Text {
                anchors.centerIn: parent
                visible: !!root.visor && completa.status !== Image.Ready
                text: "Abriendo la foto…"
                color: "white"; font.pixelSize: 15
            }
            RowLayout {
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                spacing: 8
                Text {
                    Layout.fillWidth: true
                    elide: Text.ElideMiddle
                    color: "white"; font.pixelSize: 14
                    text: (root.visor?.nombre ?? "") + (root.visor?.fecha ? " · " + root.hora(root.visor.fecha * 1000) : "")
                }
                Boton { simbolo: "download"; texto: "Guardar"; onClicked: root.enviar({ t: "traer", ruta: root.visor.ruta }) }
                Boton { simbolo: "open_in_new"; onClicked: Quickshell.execDetached(["xdg-open", root.visor.imagen || root.visor.ruta]) }
                Boton { simbolo: "close"; onClicked: root.visor = null }
            }
        }
    }
}
