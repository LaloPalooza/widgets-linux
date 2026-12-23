pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.mascota
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Personaje, estilo y colores de la mascota + comportamiento. Sección del panel de Ajustes y pestaña «Estilo» de su panel.
// Se guarda en ~/.config/lalo-widgets/mascota.json.
ColumnLayout {
    id: root

    readonly property var st: MascotaState
    readonly property var a: st.ajustes
    readonly property bool busy: nombre.activeFocus || carpeta.activeFocus || tam.pressed || largo.pressed
                                 || tonoCuerpo.pressed || tonoBranquias.pressed
    spacing: 8

    component Titulo: StyledText {
        Layout.topMargin: 4
        font.pixelSize: Appearance.font.pixelSize.smallest
        font.letterSpacing: 1.2
        font.capitalization: Font.AllUppercase
        color: Appearance.colors.colSubtext
    }
    component Opciones: RowLayout {
        id: op
        property var opciones: []          // [[valor, texto]]
        property string valor
        signal elegido(string v)
        spacing: 4
        Repeater {
            model: op.opciones
            delegate: RippleButton {
                id: bo
                required property var modelData
                implicitHeight: 28
                implicitWidth: t.implicitWidth + 22
                buttonRadius: Appearance.rounding.full
                toggled: op.valor === modelData[0]
                colBackground: Appearance.colors.colLayer2
                onClicked: op.elegido(modelData[0])
                contentItem: StyledText {
                    id: t
                    horizontalAlignment: Text.AlignHCenter
                    text: bo.modelData[1]
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: bo.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1
                }
            }
        }
    }
    component Interruptor: RowLayout {
        id: fila
        property string texto
        property string clave
        Layout.fillWidth: true
        StyledText { Layout.fillWidth: true; text: fila.texto; wrapMode: Text.Wrap; color: Appearance.colors.colOnLayer0 }
        StyledSwitch {
            checked: root.a[fila.clave] !== false
            onClicked: { root.st.ajustar(fila.clave, checked); checked = Qt.binding(() => root.a[fila.clave] !== false) }
        }
    }
    component Tono: Item {
        id: tn
        property real valor: 0
        property real luz: 0.8
        readonly property bool pressed: sl.pressed
        signal soltado(real v)
        Layout.fillWidth: true
        implicitHeight: 22
        Rectangle {
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 4 }
            height: 8; radius: 4
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.00; color: Qt.hsla(0.00, 0.7, tn.luz, 1) }
                GradientStop { position: 0.17; color: Qt.hsla(0.17, 0.7, tn.luz, 1) }
                GradientStop { position: 0.33; color: Qt.hsla(0.33, 0.7, tn.luz, 1) }
                GradientStop { position: 0.50; color: Qt.hsla(0.50, 0.7, tn.luz, 1) }
                GradientStop { position: 0.67; color: Qt.hsla(0.67, 0.7, tn.luz, 1) }
                GradientStop { position: 0.83; color: Qt.hsla(0.83, 0.7, tn.luz, 1) }
                GradientStop { position: 1.00; color: Qt.hsla(1.00, 0.7, tn.luz, 1) }
            }
        }
        Slider {
            id: sl
            anchors.fill: parent
            from: 0; to: 1
            value: tn.valor
            background: Item {}
            handle: Rectangle {
                x: sl.leftPadding + sl.visualPosition * (sl.availableWidth - width)
                y: sl.topPadding + sl.availableHeight / 2 - height / 2
                width: 16; height: 16; radius: 8
                color: Qt.hsla(sl.value, 0.7, tn.luz, 1)
                border.width: 2
                border.color: Appearance.colors.colOnLayer0
            }
            onPressedChanged: if (!pressed) tn.soltado(value)
        }
    }

    // Una tarjeta por personaje: la que eliges es la que cuelga de la barra
    Titulo { text: "Personaje" }
    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        Repeater {
            model: root.st.personajes
            delegate: Rectangle {
                id: tarjeta
                required property var modelData
                readonly property bool sel: root.st.personaje === modelData.id
                readonly property color tinta: sel ? Appearance.colors.colOnPrimaryContainer : Appearance.colors.colOnLayer1
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 158
                radius: Appearance.rounding.normal
                color: sel ? Appearance.colors.colPrimaryContainer
                     : toca.containsMouse ? Appearance.colors.colLayer2Hover : Appearance.colors.colLayer2
                border.width: 2
                border.color: sel ? Appearance.m3colors.m3primary : "transparent"
                Behavior on color { ColorAnimation { duration: 160 } }
                ColumnLayout {
                    anchors.centerIn: parent
                    spacing: 1
                    Ajolote {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.bottomMargin: 6
                        implicitWidth: 112; implicitHeight: 97
                        personaje: tarjeta.modelData.id
                        animo: toca.containsMouse ? "feliz" : "normal"
                        ojos: root.st.ojosDe(tarjeta.modelData.id)
                        contorno: root.a.contorno
                        animado: !Modo.optimizado
                        cuerpo: root.st.colorCuerpo
                        branquias: root.st.colorBranquias
                        mejillas: root.st.colorMejillas
                        colorOjos: root.st.colorOjos
                    }
                    StyledText { Layout.alignment: Qt.AlignHCenter; text: tarjeta.modelData.tipo; font.weight: Font.DemiBold; color: tarjeta.tinta }
                    StyledText {
                        Layout.alignment: Qt.AlignHCenter
                        text: root.st.nombreDe(tarjeta.modelData.id) + (tarjeta.sel ? " · en tu barra" : "")
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: tarjeta.tinta
                        opacity: 0.8
                    }
                }
                MouseArea {
                    id: toca
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        if (nombre.activeFocus) root.st.ponerNombre(nombre.text)      // antes de cambiar, guarda lo escrito
                        root.st.ajustar("personaje", tarjeta.modelData.id)
                        nombre.text = root.st.nombre
                        root.st.sentir("feliz", 1800)
                    }
                }
            }
        }
    }
    Titulo { text: "Nombre" }
    ToolbarTextField {
        id: nombre
        Layout.fillWidth: true
        Layout.fillHeight: false
        implicitHeight: 34
        colBackground: Appearance.colors.colLayer1
        text: root.st.nombre
        maximumLength: 16
        onEditingFinished: root.st.ponerNombre(text)
    }

    Titulo { text: "Color" }
    Flow {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: root.st.variedades
            delegate: RippleButton {
                id: va
                required property var modelData
                readonly property color c1: modelData.id === "tema" ? Appearance.m3colors.m3primaryFixed
                                          : modelData.id === "propio" ? root.a.cuerpo : modelData.cuerpo
                readonly property color c2: modelData.id === "tema" ? Appearance.m3colors.m3primary
                                          : modelData.id === "propio" ? root.a.branquias : modelData.branquias
                implicitHeight: 30
                implicitWidth: filaV.implicitWidth + 18
                buttonRadius: Appearance.rounding.full
                toggled: root.a.variedad === modelData.id
                colBackground: Appearance.colors.colLayer2
                onClicked: root.st.ajustar("variedad", modelData.id)
                contentItem: RowLayout {
                    id: filaV
                    spacing: 5
                    Rectangle {
                        implicitWidth: 16; implicitHeight: 16; radius: 8
                        color: va.c1
                        border.width: 3; border.color: va.c2
                    }
                    StyledText {
                        text: va.modelData.nombre
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: va.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1
                    }
                }
            }
        }
    }
    StyledText {
        visible: root.a.variedad === "tema"
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        text: "Sigue el color del tema de end-4: cambia solo con el fondo o con el selector de Colores."
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colSubtext
    }
    ColumnLayout {
        visible: root.a.variedad === "propio"
        Layout.fillWidth: true
        spacing: 2
        StyledText { text: "Cuerpo"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
        Tono {
            id: tonoCuerpo
            luz: 0.84
            valor: Math.max(0, Qt.color(root.a.cuerpo).hslHue)
            onSoltado: v => root.st.ajustar("cuerpo", Qt.hsla(v, 0.7, 0.84, 1).toString())
        }
        StyledText { text: root.st.arana ? "Patas" : "Branquias"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
        Tono {
            id: tonoBranquias
            luz: 0.6
            valor: Math.max(0, Qt.color(root.a.branquias).hslHue)
            onSoltado: v => root.st.ajustar("branquias", Qt.hsla(v, 0.72, 0.6, 1).toString())
        }
    }

    Titulo { text: "Ojos" }
    Opciones {
        opciones: [["pixel", "Pixel"], ["redondos", "Redondos"], ["brillantes", "Brillantes"], ["kawaii", "Kawaii"]]
        valor: root.st.ojos
        onElegido: v => root.st.ponerOjos(v)
    }
    Interruptor { texto: "Contorno"; clave: "contorno" }

    Titulo { text: "Tamaño y hilo" }
    StyledSlider {
        id: tam
        Layout.fillWidth: true
        configuration: StyledSlider.Configuration.S
        from: 0.7; to: 1.4
        value: root.a.tamano
        usePercentTooltip: false
        tooltipContent: Math.round(value * 100) + "%"
        onPressedChanged: if (!pressed) root.st.ajustar("tamano", Math.round(value * 20) / 20)
    }
    Opciones {
        opciones: [["cadena", "Cadenita"], ["hilo", "Hilo"], ["ninguno", "Sin hilo"]]
        valor: root.st.tipoHilo
        onElegido: v => root.st.ajustar("tipoHilo", v)
    }
    StyledSlider {
        id: largo
        visible: root.st.tipoHilo !== "ninguno"
        Layout.fillWidth: true
        configuration: StyledSlider.Configuration.S
        from: 30; to: 180
        value: root.a.hilo
        usePercentTooltip: false
        tooltipContent: Math.round(value) + " px"
        onPressedChanged: if (!pressed) root.st.ajustar("hilo", Math.round(value))
    }

    Titulo { text: "Comportamiento" }
    Interruptor { texto: "Abrir su panel al pasar el mouse (si no, con clic)"; clave: "abrirAlPasar" }
    Interruptor { texto: "Columpiarse"; clave: "columpio" }
    RowLayout {
        StyledText { Layout.fillWidth: true; text: "Asomarse a chismosear"; color: Appearance.colors.colOnLayer1; font.pixelSize: Appearance.font.pixelSize.small }
        Opciones { opciones: [["nunca", "Nunca"], ["poco", "Poco"], ["normal", "Normal"], ["mucho", "Mucho"]]; valor: root.a.chisme; onElegido: v => root.st.ajustar("chisme", v) }
    }
    Interruptor { texto: "Seguir el mouse con la mirada"; clave: "seguirMouse" }
    Interruptor { texto: "Bailar con la música"; clave: "musica" }
    Interruptor { texto: "Sudar si la laptop se calienta y cansarse con poca batería"; clave: "sistema" }
    Interruptor { texto: "Sorprenderse con las notificaciones (también las del celular)"; clave: "avisos" }
    Interruptor { texto: "Festividades y antojos (café de olla, taco, chela del viernes, Día de Muertos…)"; clave: "festividades" }
    Interruptor { texto: "Dormir de 1 a 6 de la mañana"; clave: "dormir" }

    Titulo { text: "La misma en el celular" }
    RowLayout {
        Layout.fillWidth: true
        StyledText { Layout.fillWidth: true; text: "Compartir su vida con la Capa de Lalo (misma wifi)"; wrapMode: Text.Wrap; color: Appearance.colors.colOnLayer0 }
        StyledSwitch {
            checked: root.a.sincronizar === true
            onClicked: { root.st.ajustar("sincronizar", checked); checked = Qt.binding(() => root.a.sincronizar === true) }
        }
    }
    StyledText {
        visible: root.a.sincronizar === true && root.st.codigoEnlace !== ""
        text: root.st.codigoEnlace.slice(0, 5) + "-" + root.st.codigoEnlace.slice(5)
        font.pixelSize: 22; font.weight: Font.Bold; font.letterSpacing: 2
        color: Appearance.m3colors.m3primary
    }
    StyledText {
        visible: root.a.sincronizar === true
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
        text: (root.st.puertoOcupado ? "El puerto 1763 está ocupado por otro programa; sigo intentando." : root.st.codigoEnlace === "" ? "Preparando el código…"
              : "Escribe este código en el celular: panel de la mascota → Estilo → «La misma en la laptop».")
              + (root.st.ultimoEnlace ? "\nÚltima vez: " + root.st.hora(root.st.ultimoEnlace) : "")
    }

    Titulo { text: "Carpeta que ordena" }
    ToolbarTextField {
        id: carpeta
        Layout.fillWidth: true
        Layout.fillHeight: false
        implicitHeight: 34
        colBackground: Appearance.colors.colLayer1
        placeholderText: "Descargas (por defecto)"
        text: root.a.carpeta
        onEditingFinished: root.st.ajustar("carpeta", text.trim())
    }
}
