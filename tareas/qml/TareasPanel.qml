pragma ComponentBehavior: Bound

import qs
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.sistema
import qs.modules.ii.tareas
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets

// Administrador de tareas: Procesos, Rendimiento e Inicio. Pestaña de la barra lateral izquierda.
Item {
    id: root

    property bool shown: GlobalStates.sidebarLeftOpen && SwipeView.isCurrentItem
    property int pestana: 0                 // 0 procesos, 1 rendimiento, 2 inicio
    property int elegido: -1                // pid seleccionado
    property string orden: "cpu"            // cpu, ram, nombre
    property bool soloMios: true
    property string confirmar: ""           // "forzar" tras el primer clic
    property bool contandoProcesos: false
    property bool contandoSistema: false

    readonly property var filtrados: {
        const q = buscar.text.trim().toLowerCase()
        const lista = TareasState.procesos.filter(p => (!root.soloMios || p.mio)
            && (!q || p.nombre.toLowerCase().includes(q) || p.cmd.toLowerCase().includes(q) || String(p.pid) === q))
        const por = {
            cpu: (a, b) => b.cpu - a.cpu || b.ram - a.ram,
            ram: (a, b) => b.ram - a.ram,
            nombre: (a, b) => a.nombre.localeCompare(b.nombre) || a.pid - b.pid
        }[root.orden]
        return lista.sort(por)
    }
    readonly property var seleccion: TareasState.procesos.find(p => p.pid === root.elegido) ?? null
    readonly property var filasInicio: {     // con una cabecera por fuente
        const filas = []
        let fuente = ""
        for (const e of TareasState.inicio) {
            if (e.fuente !== fuente) { fuente = e.fuente; filas.push({ cabecera: fuente }) }
            filas.push(e)
        }
        return filas
    }
    readonly property real cpuTotal: TareasState.procesos.reduce((s, p) => s + p.cpu, 0)

    function mb(bytes) {
        const m = (bytes ?? 0) / 1048576
        return m >= 1024 ? (m / 1024).toFixed(1) + " GB" : Math.round(m) + " MB"
    }
    function contar() {
        const p = shown && pestana === 0, s = shown && pestana === 1
        if (p !== contandoProcesos) { contandoProcesos = p; TareasState.viewers += p ? 1 : -1 }
        if (s !== contandoSistema) { contandoSistema = s; SistemaState.viewers += s ? 1 : -1 }
        if (shown && pestana === 2 && !TareasState.inicio.length) TareasState.cargarInicio()
    }
    onShownChanged: contar()
    onPestanaChanged: contar()
    Component.onCompleted: contar()
    Component.onDestruction: { shown = false; contar() }

    // Lista estable: actualizar en su lugar para no perder el desplazamiento ni la selección
    onFiltradosChanged: {
        const lista = filtrados
        for (let i = 0; i < lista.length; i++) {
            const p = { pid: lista[i].pid, nombre: lista[i].nombre, usuario: lista[i].usuario, mio: lista[i].mio,
                        cpu: lista[i].cpu, ram: lista[i].ram, hilos: lista[i].hilos, nice: lista[i].nice }
            if (i < modelo.count) modelo.set(i, p); else modelo.append(p)
        }
        if (modelo.count > lista.length) modelo.remove(lista.length, modelo.count - lista.length)
    }
    ListModel { id: modelo }

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string texto
        implicitHeight: 30
        implicitWidth: fila.implicitWidth + 20
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        opacity: enabled ? 1 : 0.45
        contentItem: RowLayout {
            id: fila
            spacing: 5
            MaterialSymbol {
                visible: b.simbolo.length > 0
                text: b.simbolo
                iconSize: 16
                color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
            }
            StyledText {
                visible: b.texto.length > 0
                text: b.texto
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
            }
        }
    }

    ColumnLayout {
        anchors { fill: parent; margins: 10 }
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: [["list_alt", "Procesos"], ["monitoring", "Rendimiento"], ["rocket_launch", "Inicio"]]
                delegate: Boton {
                    required property var modelData
                    required property int index
                    simbolo: modelData[0]
                    texto: modelData[1]
                    toggled: root.pestana === index
                    onClicked: root.pestana = index
                }
            }
        }

        // ------------------------------------------------------------ Procesos
        ColumnLayout {
            visible: root.pestana === 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 6

            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                TextField {
                    id: buscar
                    Layout.fillWidth: true
                    placeholderText: "Buscar proceso o PID"
                    color: Appearance.colors.colOnLayer0
                    placeholderTextColor: Appearance.colors.colSubtext
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    background: Rectangle { radius: Appearance.rounding.full; color: Appearance.colors.colLayer2 }
                    leftPadding: 12
                }
                Boton { simbolo: "person"; texto: "Míos"; toggled: root.soloMios; onClicked: root.soloMios = !root.soloMios }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                StyledText {
                    Layout.fillWidth: true
                    text: root.filtrados.length + " procesos · CPU " + Math.round(root.cpuTotal) + "%"
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colSubtext
                }
                Repeater {
                    model: [["cpu", "CPU"], ["ram", "Memoria"], ["nombre", "Nombre"]]
                    delegate: Boton {
                        required property var modelData
                        texto: modelData[1]
                        implicitHeight: 24
                        toggled: root.orden === modelData[0]
                        onClicked: root.orden = modelData[0]
                    }
                }
            }

            ListView {
                id: lista
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 2
                model: modelo
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                delegate: RippleButton {
                    id: fila
                    required property int pid
                    required property string nombre
                    required property string usuario
                    required property bool mio
                    required property real cpu
                    required property real ram
                    required property int nice
                    readonly property var entrada: DesktopEntries.heuristicLookup(nombre)
                    readonly property string icono: Quickshell.iconPath(entrada?.icon || nombre, true)
                    width: lista.width - 8
                    implicitHeight: 34
                    buttonRadius: Appearance.rounding.small
                    toggled: root.elegido === pid
                    colBackground: "transparent"
                    colBackgroundHover: Appearance.colors.colLayer2Hover
                    onClicked: { root.elegido = pid; root.confirmar = "" }
                    contentItem: RowLayout {
                        spacing: 8
                        IconImage { visible: fila.icono.length > 0; implicitSize: 18; source: fila.icono }
                        MaterialSymbol {
                            visible: fila.icono.length === 0
                            text: fila.mio ? "terminal" : "settings"
                            iconSize: 18
                            color: fila.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colSubtext
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            StyledText {
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                                text: fila.entrada?.name ?? fila.nombre
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: fila.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer0
                            }
                            StyledText {
                                text: fila.pid + (fila.mio ? "" : " · " + fila.usuario) + (fila.nice > 0 ? " · prioridad baja" : "")
                                font.pixelSize: Appearance.font.pixelSize.smallest
                                color: fila.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colSubtext
                            }
                        }
                        StyledText {
                            Layout.preferredWidth: 46
                            horizontalAlignment: Text.AlignRight
                            text: fila.cpu.toFixed(1) + "%"
                            font.pixelSize: Appearance.font.pixelSize.smaller
                            color: fila.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer0
                        }
                        StyledText {
                            Layout.preferredWidth: 58
                            horizontalAlignment: Text.AlignRight
                            text: root.mb(fila.ram)
                            font.pixelSize: Appearance.font.pixelSize.smaller
                            color: fila.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer0
                        }
                    }
                }
                StyledText {
                    anchors.centerIn: parent
                    visible: modelo.count === 0
                    text: TareasState.procesos.length ? "Sin resultados" : "Leyendo procesos…"
                    color: Appearance.colors.colSubtext
                }
            }

            // Acciones sobre el proceso elegido
            Flow {
                Layout.fillWidth: true
                spacing: 6
                Boton {
                    simbolo: "close"; texto: "Finalizar tarea"
                    enabled: root.seleccion?.mio ?? false
                    onClicked: TareasState.finalizar(root.elegido)
                }
                Boton {
                    simbolo: "dangerous"
                    texto: root.confirmar === "forzar" ? "¿Seguro? Se pierde lo no guardado" : "Forzar cierre"
                    enabled: root.seleccion?.mio ?? false
                    toggled: root.confirmar === "forzar"
                    onClicked: {
                        if (root.confirmar === "forzar") { TareasState.forzar(root.elegido); root.confirmar = "" }
                        else root.confirmar = "forzar"
                    }
                }
                Boton {
                    simbolo: "low_priority"; texto: "Prioridad baja"
                    enabled: (root.seleccion?.mio ?? false) && (root.seleccion?.nice ?? 0) < 10
                    onClicked: TareasState.bajarPrioridad(root.elegido)
                }
                Boton {
                    simbolo: "folder_open"; texto: "Ubicación"
                    enabled: root.seleccion?.mio ?? false
                    onClicked: TareasState.ubicacion(root.elegido)
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                TextField {
                    id: nueva
                    Layout.fillWidth: true
                    placeholderText: "Ejecutar nueva tarea (comando)"
                    color: Appearance.colors.colOnLayer0
                    placeholderTextColor: Appearance.colors.colSubtext
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    background: Rectangle { radius: Appearance.rounding.full; color: Appearance.colors.colLayer2 }
                    leftPadding: 12
                    onAccepted: { TareasState.nuevaTarea(text); text = "" }
                }
                Boton { simbolo: "play_arrow"; texto: "Ejecutar"; onClicked: { TareasState.nuevaTarea(nueva.text); nueva.text = "" } }
            }
        }

        // ------------------------------------------------------------ Rendimiento
        Flickable {
            visible: root.pestana === 1
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentHeight: rendimiento.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            interactive: !SistemaState.ejecting
            ColumnLayout {
                id: rendimiento
                width: parent.width
                spacing: 14
                BateriaView { Layout.fillWidth: true; live: root.shown && root.pestana === 1 }
                CpuView { Layout.fillWidth: true }
                DiscosView { Layout.fillWidth: true }
            }
        }

        // ------------------------------------------------------------ Inicio
        ColumnLayout {
            visible: root.pestana === 2
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 6
            RowLayout {
                Layout.fillWidth: true
                StyledText {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    text: "Lo que arranca al iniciar sesión. Apágalo con el interruptor; se aplica en el próximo inicio."
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colSubtext
                }
                Boton { simbolo: "refresh"; texto: ""; onClicked: TareasState.cargarInicio() }
            }
            ListView {
                id: inicio
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 4
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                model: root.filasInicio
                delegate: Item {
                    id: entrada
                    required property var modelData
                    width: inicio.width - 8
                    implicitHeight: modelData.cabecera ? cabecera.implicitHeight : filaInicio.implicitHeight
                    StyledText {
                        id: cabecera
                        visible: !!entrada.modelData.cabecera
                        topPadding: 8
                        text: entrada.modelData.cabecera ?? ""
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colPrimary
                    }
                    RowLayout {
                      id: filaInicio
                      visible: !entrada.modelData.cabecera
                      width: parent.width
                      spacing: 8
                      ColumnLayout {
                          Layout.fillWidth: true
                          spacing: 0
                          StyledText {
                              Layout.fillWidth: true
                              elide: Text.ElideRight
                              text: entrada.modelData.nombre ?? ""
                              color: (entrada.modelData.activo ?? false) ? Appearance.colors.colOnLayer0 : Appearance.colors.colSubtext
                          }
                          StyledText {
                              Layout.fillWidth: true
                              elide: Text.ElideMiddle
                              text: entrada.modelData.motivo || entrada.modelData.detalle || ""
                              font.pixelSize: Appearance.font.pixelSize.smallest
                              color: Appearance.colors.colSubtext
                          }
                      }
                      StyledSwitch {
                          enabled: entrada.modelData.editable ?? false
                          opacity: enabled ? 1 : 0.45
                          checked: entrada.modelData.activo ?? false
                          onClicked: TareasState.ponerInicio(entrada.modelData.id, checked)
                      }
                    }
                }
                StyledText {
                    anchors.centerIn: parent
                    visible: inicio.count === 0
                    text: TareasState.cargandoInicio ? "Leyendo…" : "Nada arranca con la sesión"
                    color: Appearance.colors.colSubtext
                }
            }
        }

        StyledText {
            Layout.fillWidth: true
            visible: TareasState.mensaje.length > 0
            wrapMode: Text.Wrap
            text: TareasState.mensaje
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: TareasState.error ? Appearance.colors.colError : Appearance.colors.colPrimary
        }
    }
}
