//@ pragma UseQApplication
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

// Fondos de pantalla: app independiente (su propio Quickshell: qs -c lalo-fondos). No depende de que end-4 recargue.
// Busca en Wallhaven, previsualiza, descarga a ~/Imágenes/Wallpapers y aplica con switchwall.sh de end-4
// (así cambian también los colores del tema). Colores tomados de end-4 (colors.json), en vivo.
ShellRoot {
    id: root

    readonly property string home: Quickshell.env("HOME")
    readonly property string script: decodeURIComponent(Qt.resolvedUrl("fondos.py").toString().replace("file://", ""))
    readonly property string switchwall: (Quickshell.env("XDG_CONFIG_HOME") || home + "/.config") + "/quickshell/ii/scripts/colors/switchwall.sh"
    readonly property string iconos: "Material Symbols Rounded"

    // ---------------------------------------------------------------- colores de end-4
    property var c: ({})
    function col(nombre, defecto) { return c[nombre] ?? defecto }
    readonly property color fondo: col("surface_container_low", "#f4f3fa")
    readonly property color capa: col("surface_container_high", "#e8e7ef")
    readonly property color texto: col("on_surface", "#1a1b21")
    readonly property color sutil: col("on_surface_variant", "#45464f")
    readonly property color primario: col("primary", "#4a5c92")
    readonly property color sobrePrimario: col("on_primary", "#ffffff")
    readonly property color secundario: col("secondary_container", "#dce2f9")
    readonly property color sobreSecundario: col("on_secondary_container", "#141b2c")
    readonly property color rojo: col("error", "#ba1a1a")
    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || root.home + "/.local/state") + "/quickshell/user/generated/colors.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.c = JSON.parse(text()) } catch (e) {} }
    }

    // ---------------------------------------------------------------- datos
    property var resultados: []
    property var locales: []
    property string consulta: ""
    property int pagina: 0
    property int ultima: 0
    property bool buscando: false
    property string descargando: ""
    property bool aplicarAlTerminar: false
    property string mensaje: ""
    property bool error: false
    property int fuente: 0               // 0 internet, 1 mis fondos
    property var elegido: null

    function avisar(t, e) { mensaje = t; error = e; olvidar.restart() }
    function buscar(t) { consulta = t; resultados = []; pagina = 0; mas() }
    function mas() {
        if (busqueda.running) return
        buscando = true
        busqueda.command = ["python3", script, "buscar", consulta, String(pagina + 1)]
        busqueda.running = true
    }
    function descargar(id, aplicar) {
        if (descarga.running) return
        descargando = id
        aplicarAlTerminar = aplicar
        descarga.command = ["python3", script, "instalar", id]
        descarga.running = true
    }
    function aplicar(ruta) {
        aplicador.command = [switchwall, "--image", ruta]
        aplicador.running = true
        avisar("Aplicando… (end-4 cambia el fondo y los colores)", false)
    }
    function local(id) { return locales.find(l => l.nombre === "wallhaven-" + id) }
    function mb(b) { return ((b ?? 0) / 1048576).toFixed(1) + " MB" }

    Process {
        id: busqueda
        stdout: StdioCollector {
            onStreamFinished: {
                root.buscando = false
                try {
                    const d = JSON.parse(text)
                    if (d.error) { root.avisar(d.error, true); return }
                    root.resultados = root.resultados.concat(d.resultados)
                    root.pagina = d.pagina
                    root.ultima = d.ultima
                } catch (e) { root.avisar("Respuesta ilegible de fondos.py", true) }
            }
        }
    }
    Process {
        id: descarga
        stdout: StdioCollector {
            onStreamFinished: {
                root.descargando = ""
                try {
                    const d = JSON.parse(text)
                    if (d.error) { root.avisar(d.error, true); return }
                    lista.running = true
                    if (root.aplicarAlTerminar) root.aplicar(d.ruta)
                    else root.avisar("Descargado en " + d.ruta, false)
                } catch (e) { root.avisar("Respuesta ilegible de fondos.py", true) }
            }
        }
    }
    Process {
        id: lista
        running: true
        command: ["python3", root.script, "locales"]
        stdout: StdioCollector { onStreamFinished: { try { root.locales = JSON.parse(text).locales ?? [] } catch (e) {} } }
    }
    Process {
        id: aplicador
        stderr: StdioCollector { id: errAplicar }
        onExited: code => {
            if (code !== 0) root.avisar("switchwall.sh falló (" + code + "): " + errAplicar.text.slice(-200), true)
            else root.avisar("Fondo aplicado", false)
        }
    }
    Timer { id: olvidar; interval: 8000; onTriggered: root.mensaje = "" }

    IpcHandler {
        target: "fondos"
        function open(): void { ventana.visible = true }
    }

    // ---------------------------------------------------------------- interfaz
    component Boton: Rectangle {
        id: b
        property string simbolo
        property string texto
        property bool activo: false
        signal clicked
        implicitHeight: 36
        implicitWidth: fila.implicitWidth + 26
        radius: height / 2
        color: activo ? root.primario : (zona.containsMouse ? Qt.darker(root.secundario, 1.06) : root.secundario)
        opacity: enabled ? 1 : 0.45
        RowLayout {
            id: fila
            anchors.centerIn: parent
            spacing: 6
            Text {
                visible: b.simbolo.length > 0
                text: b.simbolo
                font.family: root.iconos
                font.pixelSize: 18
                color: b.activo ? root.sobrePrimario : root.sobreSecundario
            }
            Text {
                visible: b.texto.length > 0
                text: b.texto
                font.pixelSize: 13
                color: b.activo ? root.sobrePrimario : root.sobreSecundario
            }
        }
        MouseArea {
            id: zona
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: b.clicked()
        }
    }

    FloatingWindow {
        id: ventana
        title: "Fondos de pantalla"
        implicitWidth: 1100
        implicitHeight: 680
        visible: true
        color: root.fondo
        onVisibleChanged: if (!visible) Qt.quit()      // al cerrar la ventana termina la app
        Component.onCompleted: root.buscar("")

        RowLayout {
            anchors { fill: parent; margins: 14 }
            spacing: 14

            // ---------------- selector
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Boton { simbolo: "public"; texto: "Internet"; activo: root.fuente === 0; onClicked: root.fuente = 0 }
                    Boton {
                        simbolo: "folder"; texto: "Mis fondos (" + root.locales.length + ")"
                        activo: root.fuente === 1
                        onClicked: { root.fuente = 1; lista.running = true }
                    }
                    TextField {
                        id: campo
                        visible: root.fuente === 0
                        Layout.fillWidth: true
                        implicitHeight: 36
                        placeholderText: "Buscar en Wallhaven (en inglés: mountain, city night, forest…). Vacío: los más populares"
                        color: root.texto
                        placeholderTextColor: root.sutil
                        background: Rectangle { radius: 18; color: root.capa }
                        leftPadding: 14
                        onAccepted: root.buscar(text)
                    }
                    Item { visible: root.fuente === 1; Layout.fillWidth: true }
                    Boton { visible: root.fuente === 0; simbolo: "search"; texto: "Buscar"; onClicked: root.buscar(campo.text) }
                }

                GridView {
                    id: rejilla
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    cellWidth: width / Math.max(1, Math.floor(width / 200))
                    cellHeight: cellWidth * 9 / 16
                    model: root.fuente === 0 ? root.resultados : root.locales
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar {}
                    onAtYEndChanged: if (atYEnd && root.fuente === 0 && count > 0 && root.pagina < root.ultima) root.mas()
                    delegate: Item {
                        id: celda
                        required property var modelData
                        width: rejilla.cellWidth
                        height: rejilla.cellHeight
                        readonly property bool elegida: root.elegido === modelData
                        Rectangle {
                            anchors { fill: parent; margins: 4 }
                            radius: 10
                            color: root.capa
                            border.width: celda.elegida ? 3 : 0
                            border.color: root.primario
                            clip: true
                            Image {
                                anchors { fill: parent; margins: celda.elegida ? 3 : 0 }
                                source: celda.modelData.miniatura ?? ("file://" + celda.modelData.ruta)
                                sourceSize.width: 400
                                fillMode: Image.PreserveAspectCrop
                                asynchronous: true
                            }
                            Text {
                                visible: root.fuente === 0 && !!root.local(celda.modelData.id)
                                anchors { right: parent.right; top: parent.top; margins: 6 }
                                text: "download_done"
                                font.family: root.iconos
                                font.pixelSize: 18
                                color: "white"
                            }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.elegido = celda.modelData
                                onDoubleClicked: { root.elegido = celda.modelData; aplicar.clicked() }
                            }
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    text: root.buscando ? "Buscando…"
                        : root.fuente === 0 ? `${root.resultados.length} resultados · página ${root.pagina} de ${root.ultima}`
                        : root.locales.length ? "En ~/Imágenes/Wallpapers (los mismos que ve el selector de end-4)"
                        : "Aún no has descargado fondos"
                    font.pixelSize: 12
                    color: root.sutil
                }
            }

            // ---------------- vista previa
            ColumnLayout {
                Layout.preferredWidth: 420
                Layout.maximumWidth: 420
                Layout.fillHeight: true
                spacing: 10

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: width * 9 / 16
                    radius: 14
                    color: root.capa
                    clip: true
                    Image {
                        anchors.fill: parent
                        source: !root.elegido ? "" : (root.elegido.miniatura ?? ("file://" + root.elegido.ruta))
                        sourceSize.width: 840
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                    }
                    Text {
                        visible: !root.elegido
                        anchors.centerIn: parent
                        text: "Elige un fondo para verlo aquí"
                        color: root.sutil
                    }
                }

                Text {
                    Layout.fillWidth: true
                    visible: !!root.elegido
                    wrapMode: Text.Wrap
                    text: !root.elegido ? "" : root.elegido.ruta
                        ? `${root.elegido.nombre}\n${root.mb(root.elegido.peso)}`
                        : `Wallhaven ${root.elegido.id} · ${root.elegido.res} · ${root.mb(root.elegido.peso)}`
                          + (root.local(root.elegido.id) ? "\nYa descargado" : "")
                    color: root.texto
                }

                Row {
                    visible: !!root.elegido?.colores?.length
                    spacing: 6
                    Repeater {
                        model: root.elegido?.colores ?? []
                        delegate: Rectangle {
                            required property string modelData
                            width: 22; height: 22; radius: 11
                            color: modelData
                            border.width: 1
                            border.color: root.sutil
                        }
                    }
                }

                Item { Layout.fillHeight: true }

                Text {
                    Layout.fillWidth: true
                    visible: root.mensaje.length > 0
                    wrapMode: Text.Wrap
                    text: root.mensaje
                    font.pixelSize: 12
                    color: root.error ? root.rojo : root.sutil
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Boton {
                        visible: root.fuente === 0
                        enabled: !!root.elegido && !root.local(root.elegido.id) && !root.descargando
                        simbolo: "download"
                        texto: root.descargando && !root.aplicarAlTerminar ? "Descargando…" : "Descargar"
                        onClicked: if (enabled) root.descargar(root.elegido.id, false)
                    }
                    Item { Layout.fillWidth: true }
                    Boton {
                        id: aplicar
                        enabled: !!root.elegido && !root.descargando
                        activo: true
                        simbolo: "wallpaper"
                        texto: root.descargando && root.aplicarAlTerminar ? "Descargando…" : "Aplicar"
                        onClicked: {
                            const e = root.elegido
                            if (!e || !enabled) return
                            if (e.ruta) root.aplicar(e.ruta)
                            else if (root.local(e.id)) root.aplicar(root.local(e.id).ruta)
                            else root.descargar(e.id, true)
                        }
                    }
                }
            }
        }
    }
}
