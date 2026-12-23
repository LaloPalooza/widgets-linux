pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.mascota
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

// Panel del ajolote (gotea desde la barra): Hoy, Foco, Pendientes, Rachas, Orden y Estilo.
Item {
    id: root

    property bool shown: true
    readonly property bool busy: escribiendo
    property bool escribiendo: false
    property string pestana: "casa"
    signal cerrar()

    readonly property var st: MascotaState
    implicitWidth: 690
    implicitHeight: columna.implicitHeight + 28
    width: implicitWidth
    height: implicitHeight

    HoverHandler { id: puntero }
    property bool hayLuna: false
    Process {
        id: buscarLuna
        command: ["sh", "-c", "test -S \"${XDG_RUNTIME_DIR:-/tmp}/lalo-luna.sock\""]
        onExited: code => root.hayLuna = code === 0
    }
    onShownChanged: if (shown) buscarLuna.running = true

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string texto
        property string ayuda
        property bool activo: false
        property color tinta: activo ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1
        implicitHeight: 30
        implicitWidth: texto ? fila.implicitWidth + 22 : 30
        buttonRadius: Appearance.rounding.full
        colBackground: activo ? Appearance.colors.colPrimary : Appearance.colors.colLayer2
        colBackgroundHover: activo ? Appearance.colors.colPrimaryHover : Appearance.colors.colLayer2Hover
        contentItem: RowLayout {
            id: fila
            spacing: 4
            MaterialSymbol {
                visible: b.simbolo !== ""
                Layout.alignment: Qt.AlignVCenter
                text: b.simbolo; iconSize: 17
                color: b.tinta
            }
            StyledText {
                visible: b.texto !== ""
                Layout.alignment: Qt.AlignVCenter
                text: b.texto
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: b.tinta
            }
        }
        StyledToolTip { text: b.ayuda; visible: b.ayuda !== "" && b.hovered }
    }
    component Pestana: RippleButton {
        id: p
        property string clave
        property string texto
        property string simbolo
        implicitHeight: 32
        implicitWidth: filaP.implicitWidth + 20
        buttonRadius: Appearance.rounding.full
        toggled: root.pestana === clave
        colBackground: "transparent"
        onClicked: root.pestana = clave
        contentItem: RowLayout {
            id: filaP
            spacing: 5
            MaterialSymbol { text: p.simbolo; iconSize: 17; color: p.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1 }
            StyledText { text: p.texto; font.pixelSize: Appearance.font.pixelSize.smaller
                         color: p.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1 }
        }
    }
    component Etiqueta: StyledText {
        font.pixelSize: Appearance.font.pixelSize.smallest
        font.letterSpacing: 1.2
        font.capitalization: Font.AllUppercase
        color: Appearance.colors.colSubtext
    }
    component Tarjeta: Rectangle {
        id: t
        property string titulo
        property string valor
        Layout.fillWidth: true
        implicitHeight: colT.implicitHeight + 12
        radius: Appearance.rounding.small
        color: Appearance.colors.colLayer1
        ColumnLayout {
            id: colT
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 10 }
            spacing: 0
            Etiqueta { text: t.titulo }
            StyledText {
                Layout.fillWidth: true
                text: t.valor
                elide: Text.ElideRight
                color: Appearance.colors.colOnLayer1
            }
        }
    }
    component Campo: ToolbarTextField {
        Layout.fillWidth: true
        Layout.fillHeight: false
        implicitHeight: 34
        colBackground: Appearance.colors.colLayer1
        onActiveFocusChanged: root.escribiendo = activeFocus
    }

    ColumnLayout {
        id: columna
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
        spacing: 10

        // Pestañas
        RowLayout {
            Layout.fillWidth: true
            spacing: 2
            Pestana { clave: "casa"; texto: "Casa"; simbolo: "pets" }
            Pestana { clave: "hoy"; texto: "Hoy"; simbolo: "schedule" }
            Pestana { clave: "foco"; texto: "Foco"; simbolo: "timer" }
            Pestana { clave: "pendientes"; texto: "Pendientes"; simbolo: "checklist" }
            Pestana { clave: "rachas"; texto: "Rachas"; simbolo: "local_fire_department" }
            Pestana { clave: "orden"; texto: "Orden"; simbolo: "folder_managed" }
            Pestana { clave: "estilo"; texto: "Estilo"; simbolo: "palette" }
            Item { Layout.fillWidth: true }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 14

            // Columna del ajolote y resumen
            ColumnLayout {
                visible: root.pestana !== "casa"
                Layout.preferredWidth: 180
                Layout.minimumWidth: 180
                Layout.maximumWidth: 180
                Layout.alignment: Qt.AlignTop
                spacing: 6
                Item {
                    Layout.fillWidth: true
                    implicitHeight: 140
                    Ajolote {
                        id: grande
                        anchors.centerIn: parent
                        width: 160; height: 139
                        animo: root.escribiendo && root.st.pasajero === "" && root.st.animo === "normal" ? "escucha" : root.st.animo
                        accesorio: root.st.accesorio
                        personaje: root.st.personaje
                        ojos: root.st.ojos
                        contorno: root.st.ajustes.contorno
                        animado: !Modo.optimizado
                        cuerpo: root.st.colorCuerpo
                        branquias: root.st.colorBranquias
                        mejillas: root.st.colorMejillas
                        colorOjos: root.st.colorOjos
                        mirada: {
                            if (!puntero.hovered) return Qt.point(0, 0.2)
                            const c = grande.mapToItem(root, grande.width / 2, grande.height * 0.42)
                            const dx = puntero.point.position.x - c.x, dy = puntero.point.position.y - c.y
                            const d = Math.max(1, Math.hypot(dx, dy)), f = Math.min(1, d / 140)
                            return Qt.point(dx / d * f, dy / d * f)
                        }
                        MouseArea {
                            anchors.fill: parent
                            onClicked: { root.st.sentir("feliz", 1500); root.st.acariciar() }
                            onDoubleClicked: root.st.sentir("enamorado", 3000)
                        }
                    }
                }
                StyledText {
                    Layout.alignment: Qt.AlignHCenter
                    text: root.escribiendo && root.st.animo === "normal" ? "Te escucho" : root.st.leyenda
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    font.weight: Font.DemiBold
                    color: Appearance.colors.colOnLayer0
                }
                Tarjeta {
                    titulo: "Pendientes"
                    valor: root.st.pendientes.length ? root.st.pendientes.length + " · " + root.st.pendientes[0].texto : "Nada pendiente"
                }
                Tarjeta {
                    titulo: "Avisos"
                    valor: root.st.recordatorios.length ? root.st.hora(root.st.recordatorios[0].cuando) + " · " + root.st.recordatorios[0].texto : "Ninguno"
                }
                Tarjeta {
                    titulo: "Hábitos"
                    valor: {
                        const hs = root.st.habitos
                        if (!hs.length) return "Todavía ninguno"
                        const racha = Math.max(...hs.map(h => h.racha || 0))
                        if (hs.length === 1) return hs[0].nombre + " " + root.st.hechoHoy(hs[0]) + "/" + hs[0].meta + (racha > 0 ? " · racha " + racha : "")
                        const listos = hs.filter(h => root.st.hechoHoy(h) >= h.meta).length
                        return listos + " de " + hs.length + " listos" + (racha > 0 ? " · racha " + racha : "")
                    }
                }
            }

            // Contenido de la pestaña
            Item {
                Layout.fillWidth: true
                Layout.preferredWidth: 420
                Layout.alignment: Qt.AlignTop
                implicitHeight: 330
                clip: true
                Loader {
                    anchors.fill: parent
                    sourceComponent: ({ casa: casaVista, hoy: hoy, foco: focoVista, pendientes: pendientesVista, rachas: rachasVista,
                                        orden: ordenVista, estilo: estiloVista })[root.pestana]
                }
            }
        }

        // Hablarle
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Campo {
                id: frase
                placeholderText: "Dile algo a " + root.st.nombre + ": «recuérdame llamar a Flor a las 6»"
                onAccepted: enviar()
                function enviar() { if (text.trim()) { root.st.decir(text); text = "" } }
                Keys.onEscapePressed: root.cerrar()
            }
            Boton {
                visible: root.hayLuna
                simbolo: "mic"
                ayuda: "Hablarle por voz (con Luna)"
                onClicked: Quickshell.execDetached(["qs", "-c", "ii", "ipc", "call", "luna", "abrir"])
            }
            Boton { simbolo: "arrow_upward"; activo: true; ayuda: "Enviar"; onClicked: frase.enviar() }
        }
        StyledText {
            Layout.fillWidth: true
            visible: root.st.globo !== "" && root.pestana !== "casa"
            wrapMode: Text.Wrap
            text: root.st.globo
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: Appearance.m3colors.m3primary
        }
    }

    // ---------- Casa ----------
    Component { id: casaVista; MascotaCasa {} }

    // ---------- Hoy ----------
    Component {
        id: hoy
        ColumnLayout {
            spacing: 8
            Etiqueta { text: root.st.foco ? (root.st.descanso ? "Descanso" : "Foco" + (root.st.foco.etiqueta ? ": " + root.st.foco.etiqueta : "")) : "Listo para arrancar" }
            StyledText {
                text: root.st.textoFoco
                font.pixelSize: 44
                font.weight: Font.Bold
                font.family: Appearance.font.family.numbers ?? Appearance.font.family.main
                color: root.st.foco ? Appearance.m3colors.m3primary : Appearance.colors.colOnLayer0
            }
            RowLayout {
                spacing: 6
                visible: !root.st.foco
                Boton { texto: "Foco 25"; activo: true; onClicked: root.st.ejecutar(["foco", "25"]) }
                Repeater {
                    model: [5, 10, 15, 30]
                    delegate: Boton {
                        required property int modelData
                        texto: modelData + " min"
                        onClicked: root.st.ejecutar(["foco", String(modelData)])
                    }
                }
            }
            RowLayout {
                spacing: 6
                visible: !!root.st.foco
                Boton {
                    texto: root.st.foco?.pausado ? "Seguir" : "Pausa"; activo: true
                    simbolo: root.st.foco?.pausado ? "play_arrow" : "pause"
                    onClicked: root.st.ejecutar([root.st.foco?.pausado ? "foco-seguir" : "foco-pausa"])
                }
                Boton {
                    texto: "Cortar"; simbolo: "stop"
                    onClicked: { root.st.ejecutar(["foco-cortar"]); root.st.sentir("enojado", 1600) }
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Cristal.borde }
            Etiqueta { text: "Hoy" }
            Repeater {
                model: root.st.pendientes.slice(0, 3)
                delegate: RowLayout {
                    id: pf
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 6
                    MaterialSymbol { text: "radio_button_unchecked"; iconSize: 16; color: Appearance.colors.colSubtext
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: { root.st.ejecutar(["hecho", pf.modelData.id]); root.st.sentir("feliz", 1500) } } }
                    StyledText { Layout.fillWidth: true; text: pf.modelData.texto; elide: Text.ElideRight; color: Appearance.colors.colOnLayer1 }
                }
            }
            Repeater {
                model: root.st.habitos.slice(0, 3)
                delegate: RowLayout {
                    id: hf
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 6
                    MaterialSymbol { text: "local_fire_department"; iconSize: 16; fill: hf.modelData.racha > 0 ? 1 : 0
                                     color: Appearance.m3colors.m3primary }
                    StyledText { Layout.fillWidth: true; text: hf.modelData.nombre; elide: Text.ElideRight; color: Appearance.colors.colOnLayer1 }
                    StyledText { text: root.st.hechoHoy(hf.modelData) + "/" + hf.modelData.meta; color: Appearance.colors.colSubtext }
                    Boton { simbolo: "add"; implicitHeight: 24; implicitWidth: 24; onClicked: root.st.ejecutar(["habito-sumar", hf.modelData.id]) }
                }
            }
            StyledText {
                visible: !root.st.pendientes.length && !root.st.habitos.length
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: "Nada pendiente. El foco son 25 minutos de corrido y 5 de pausa."
                color: Appearance.colors.colSubtext
                font.pixelSize: Appearance.font.pixelSize.smaller
            }
            Item { Layout.fillHeight: true }
        }
    }

    // ---------- Foco ----------
    Component {
        id: focoVista
        ColumnLayout {
            spacing: 8
            Etiqueta { text: root.st.foco ? (root.st.descanso ? "Descanso" : "Foco en marcha") : "Foco" }
            StyledText {
                text: root.st.textoFoco
                font.pixelSize: 56
                font.weight: Font.Bold
                font.family: Appearance.font.family.numbers ?? Appearance.font.family.main
                color: root.st.foco ? Appearance.m3colors.m3primary : Appearance.colors.colOnLayer0
            }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 6; radius: 3
                color: Appearance.colors.colLayer2
                Rectangle {
                    height: parent.height; radius: 3
                    width: root.st.foco ? parent.width * (1 - root.st.restante / (root.st.foco.minutos * 60)) : 0
                    color: Appearance.m3colors.m3primary
                }
            }
            Campo { id: etiqueta; visible: !root.st.foco; placeholderText: "¿En qué te vas a enfocar? (opcional)" }
            Flow {
                Layout.fillWidth: true
                spacing: 6
                visible: !root.st.foco
                Repeater {
                    model: [25, 40, 50, 90]
                    delegate: Boton {
                        required property int modelData
                        texto: "Foco " + modelData
                        activo: modelData === 25
                        onClicked: root.st.ejecutar(["foco", String(modelData), etiqueta.text.trim()])
                    }
                }
                Boton { texto: "Descanso 5"; simbolo: "coffee"; onClicked: root.st.ejecutar(["foco", "5", "descanso"]) }
                Boton { texto: "Descanso 15"; simbolo: "self_improvement"; onClicked: root.st.ejecutar(["foco", "15", "descanso"]) }
            }
            RowLayout {
                visible: !!root.st.foco
                spacing: 6
                Boton {
                    texto: root.st.foco?.pausado ? "Seguir" : "Pausa"; activo: true
                    simbolo: root.st.foco?.pausado ? "play_arrow" : "pause"
                    onClicked: root.st.ejecutar([root.st.foco?.pausado ? "foco-seguir" : "foco-pausa"])
                }
                Boton { texto: "Cortar"; simbolo: "stop"; onClicked: { root.st.ejecutar(["foco-cortar"]); root.st.sentir("enojado", 1600) } }
            }
            StyledText {
                text: "Hoy llevas " + (root.st.datos.focos?.[root.st.hoy()] ?? 0) + " min de foco."
                color: Appearance.colors.colSubtext
                font.pixelSize: Appearance.font.pixelSize.smaller
            }
            StyledText {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: "También puedes escribirle «foco de 40 en la tesis». Mientras dure, " + root.st.nombre + " se pone su banda y te cuida el tiempo."
                color: Appearance.colors.colSubtext
                font.pixelSize: Appearance.font.pixelSize.smallest
            }
            Item { Layout.fillHeight: true }
        }
    }

    // ---------- Pendientes ----------
    Component {
        id: pendientesVista
        ColumnLayout {
            spacing: 6
            RowLayout {
                Layout.fillWidth: true
                Campo {
                    id: nuevo
                    placeholderText: "Nuevo pendiente"
                    onAccepted: agregar()
                    function agregar() { if (text.trim()) { root.st.ejecutar(["decir", "anota " + text.trim()]); text = "" } }
                }
                Boton { simbolo: "add"; activo: true; onClicked: nuevo.agregar() }
            }
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentHeight: listas.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ColumnLayout {
                    id: listas
                    width: parent.width
                    spacing: 4
                    Repeater {
                        model: root.st.datos.pendientes ?? []
                        delegate: RowLayout {
                            id: fp
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 6
                            MaterialSymbol {
                                text: fp.modelData.hecho ? "check_circle" : "radio_button_unchecked"
                                fill: fp.modelData.hecho ? 1 : 0
                                iconSize: 18
                                color: fp.modelData.hecho ? Appearance.m3colors.m3primary : Appearance.colors.colSubtext
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                            onClicked: { root.st.ejecutar(["hecho", fp.modelData.id]); if (!fp.modelData.hecho) root.st.sentir("feliz", 1500) } }
                            }
                            StyledText {
                                Layout.fillWidth: true
                                text: fp.modelData.texto
                                elide: Text.ElideRight
                                font.strikeout: !!fp.modelData.hecho
                                color: fp.modelData.hecho ? Appearance.colors.colSubtext : Appearance.colors.colOnLayer1
                            }
                            Boton { simbolo: "close"; implicitWidth: 24; implicitHeight: 24; colBackground: "transparent"
                                    onClicked: root.st.ejecutar(["borrar", fp.modelData.id]) }
                        }
                    }
                    Etiqueta { Layout.topMargin: 8; text: "Recordatorios" }
                    Repeater {
                        model: root.st.recordatorios
                        delegate: RowLayout {
                            id: fr
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 6
                            MaterialSymbol { text: fr.modelData.repetir ? "event_repeat" : "alarm"; iconSize: 18; color: Appearance.m3colors.m3primary }
                            StyledText { text: root.st.hora(fr.modelData.cuando); color: Appearance.m3colors.m3primary
                                         font.pixelSize: Appearance.font.pixelSize.smaller }
                            StyledText { Layout.fillWidth: true; text: fr.modelData.texto; elide: Text.ElideRight; color: Appearance.colors.colOnLayer1 }
                            Boton { simbolo: "close"; implicitWidth: 24; implicitHeight: 24; colBackground: "transparent"
                                    onClicked: root.st.ejecutar(["borrar", fr.modelData.id]) }
                        }
                    }
                    StyledText {
                        Layout.fillWidth: true
                        visible: !root.st.recordatorios.length
                        wrapMode: Text.Wrap
                        text: "Para un recordatorio, díselo con la hora: «recuérdame sacar la pizza en 20 minutos», «recuérdame tomar agua todos los días a las 11»."
                        color: Appearance.colors.colSubtext
                        font.pixelSize: Appearance.font.pixelSize.smaller
                    }
                }
            }
        }
    }

    // ---------- Rachas (hábitos) ----------
    Component {
        id: rachasVista
        ColumnLayout {
            spacing: 6
            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Campo { id: nombreH; placeholderText: "Nuevo hábito"; onAccepted: agregar.clicked() }
                Boton { simbolo: "remove"; implicitWidth: 26; onClicked: meta.n = Math.max(1, meta.n - 1) }
                StyledText { id: meta; property int n: 1; text: n + "×"; color: Appearance.colors.colOnLayer1 }
                Boton { simbolo: "add"; implicitWidth: 26; onClicked: meta.n = Math.min(50, meta.n + 1) }
                Campo { id: horaH; Layout.fillWidth: false; implicitWidth: 70; placeholderText: "--:--"; inputMask: "99:99;-" }
                Boton {
                    id: agregar
                    simbolo: "check"; activo: true
                    onClicked: {
                        if (!nombreH.text.trim()) return
                        const h = /^\d\d:\d\d$/.test(horaH.text) ? horaH.text : ""
                        root.st.ejecutar(["habito-nuevo", nombreH.text.trim(), String(meta.n), h])
                        nombreH.text = ""; horaH.text = ""; meta.n = 1
                    }
                }
            }
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentHeight: listaH.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ColumnLayout {
                    id: listaH
                    width: parent.width
                    spacing: 6
                    Repeater {
                        model: root.st.habitos
                        delegate: Rectangle {
                            id: hab
                            required property var modelData
                            readonly property int hechos: root.st.hechoHoy(modelData)
                            Layout.fillWidth: true
                            implicitHeight: colH.implicitHeight + 14
                            radius: Appearance.rounding.small
                            color: Appearance.colors.colLayer1
                            ColumnLayout {
                                id: colH
                                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 10 }
                                spacing: 4
                                RowLayout {
                                    Layout.fillWidth: true
                                    StyledText { Layout.fillWidth: true; text: hab.modelData.nombre; elide: Text.ElideRight
                                                 color: Appearance.colors.colOnLayer1; font.weight: Font.DemiBold }
                                    StyledText { visible: !!hab.modelData.hora; text: hab.modelData.hora; color: Appearance.colors.colSubtext
                                                 font.pixelSize: Appearance.font.pixelSize.smaller }
                                    Boton { simbolo: "remove"; implicitWidth: 24; implicitHeight: 24
                                            onClicked: root.st.ejecutar(["habito-sumar", hab.modelData.id, "-1"]) }
                                    StyledText { text: hab.hechos + "/" + hab.modelData.meta; color: Appearance.colors.colOnLayer1 }
                                    Boton { simbolo: "add"; activo: true; implicitWidth: 24; implicitHeight: 24
                                            onClicked: root.st.ejecutar(["habito-sumar", hab.modelData.id]) }
                                    StyledText { text: "Racha " + (hab.modelData.racha || 0); color: Appearance.m3colors.m3primary
                                                 font.pixelSize: Appearance.font.pixelSize.smaller }
                                    Boton { simbolo: "delete"; implicitWidth: 24; implicitHeight: 24; colBackground: "transparent"
                                            onClicked: root.st.ejecutar(["habito-borrar", hab.modelData.id]) }
                                }
                                RowLayout {          // la semana: lunes a domingo
                                    spacing: 4
                                    Repeater {
                                        model: 7
                                        delegate: Rectangle {
                                            id: dia
                                            required property int index
                                            readonly property date fecha: {
                                                const n = new Date(), lunes = new Date(n)
                                                lunes.setDate(n.getDate() - ((n.getDay() + 6) % 7) + index)
                                                return lunes
                                            }
                                            readonly property bool cumplido: (hab.modelData.dias?.[Qt.formatDate(fecha, "yyyy-MM-dd")] ?? 0) >= hab.modelData.meta
                                            readonly property bool esHoy: fecha.toDateString() === new Date().toDateString()
                                            implicitWidth: 24; implicitHeight: 20; radius: 6
                                            color: cumplido ? Appearance.m3colors.m3primary : Appearance.colors.colLayer2
                                            border.width: esHoy ? 1.5 : 0
                                            border.color: Appearance.m3colors.m3primary
                                            StyledText {
                                                anchors.centerIn: parent
                                                text: "LMMJVSD"[dia.index]
                                                font.pixelSize: Appearance.font.pixelSize.smallest
                                                color: dia.cumplido ? Appearance.m3colors.m3onPrimary : Appearance.colors.colSubtext
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    StyledText {
                        Layout.fillWidth: true
                        visible: !root.st.habitos.length
                        wrapMode: Text.Wrap
                        text: "El número es cuántas veces al día (8 vasos de agua) y la hora, cuándo te lo recuerdo. También: «8 vasos de agua» o «leer 1 vez a las 10 pm»."
                        color: Appearance.colors.colSubtext
                        font.pixelSize: Appearance.font.pixelSize.smaller
                    }
                }
            }
        }
    }

    // ---------- Orden ----------
    Component {
        id: ordenVista
        ColumnLayout {
            id: ov
            spacing: 8
            property var info: null
            property string resultado: ""
            readonly property string carpeta: root.st.ajustes.carpeta || ""
            function ver() { root.st.ejecutar(["orden-ver", carpeta]) }
            Component.onCompleted: ver()
            Connections {
                target: root.st
                function onRespuesta(r, args) {
                    if (args[0] === "orden-ver") ov.info = r
                    else if (args[0] === "orden-hacer") {
                        ov.resultado = r.movidos ? "Listo: moví " + r.movidos + " archivos a «" + r.destino.split("/").pop() + "»." : "No había nada suelto."
                        if (r.movidos) root.st.sentir("festeja", 3000)
                        ov.ver()
                    } else if (args[0] === "orden-deshacer") {
                        ov.resultado = r.error ?? ("Regresé " + r.regresados + " archivos a su lugar.")
                        ov.ver()
                    }
                }
            }
            Etiqueta { text: "Ordenar " + (ov.info?.carpeta ?? "Descargas").split("/").pop() }
            StyledText {
                text: ov.info ? (ov.info.total ? ov.info.total + (ov.info.total === 1 ? " archivo suelto" : " archivos sueltos") : "Todo en orden") : "Revisando…"
                font.pixelSize: Appearance.font.pixelSize.huge
                font.weight: Font.Bold
                color: Appearance.colors.colOnLayer0
            }
            RowLayout {
                spacing: 6
                Boton { texto: "Ordenar"; simbolo: "auto_fix_high"; activo: true; enabled: (ov.info?.total ?? 0) > 0
                        onClicked: root.st.ejecutar(["orden-hacer", ov.carpeta, root.st.nombre]) }
                Boton { texto: "Deshacer"; simbolo: "undo"; enabled: !!ov.info?.ultimo; onClicked: root.st.ejecutar(["orden-deshacer"]) }
                Boton { simbolo: "refresh"; ayuda: "Volver a revisar"; onClicked: ov.ver() }
            }
            Repeater {
                model: (ov.info?.grupos ?? []).slice(0, 6)
                delegate: RowLayout {
                    id: g
                    required property var modelData
                    Layout.fillWidth: true
                    MaterialSymbol {
                        text: ({ "Imágenes": "image", "Documentos": "description", "Hojas y presentaciones": "table_chart", "Audio": "music_note",
                                 "Video": "movie", "Comprimidos": "folder_zip", "Instaladores": "install_desktop", "Código": "code",
                                 "Fuentes": "font_download" })[g.modelData.tipo] ?? "draft"
                        iconSize: 17; color: Appearance.m3colors.m3primary
                    }
                    StyledText { text: g.modelData.tipo; color: Appearance.colors.colOnLayer1 }
                    StyledText { Layout.fillWidth: true; text: g.modelData.ejemplos.join(", "); elide: Text.ElideRight
                                 color: Appearance.colors.colSubtext; font.pixelSize: Appearance.font.pixelSize.smaller }
                    StyledText { text: g.modelData.cuantos; color: Appearance.colors.colOnLayer1 }
                }
            }
            StyledText {
                visible: (ov.info?.grupos?.length ?? 0) > 6
                text: "y " + (ov.info?.grupos ?? []).slice(6).reduce((n, g) => n + g.cuantos, 0) + " más de otros tipos"
                color: Appearance.colors.colSubtext
                font.pixelSize: Appearance.font.pixelSize.smaller
            }
            StyledText { visible: ov.resultado !== ""; text: ov.resultado; color: Appearance.m3colors.m3primary }
            StyledText {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: "No borra nada: solo mueve cada archivo a «Ordenado por " + root.st.nombre + "/tipo» y «Deshacer» los regresa. "
                      + "No toca carpetas ni descargas a medias. La carpeta se cambia en Estilo."
                color: Appearance.colors.colSubtext
                font.pixelSize: Appearance.font.pixelSize.smallest
            }
            Item { Layout.fillHeight: true }
        }
    }

    // ---------- Estilo ----------
    Component {
        id: estiloVista
        Flickable {
            contentHeight: aj.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            MascotaAjustes {
                id: aj
                width: parent.width - 6
                onBusyChanged: root.escribiendo = busy
            }
        }
    }
}
