pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.mascota
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Estilo y colores del ajolote + comportamiento. Sección del panel de Ajustes y pestaña «Estilo» de su panel.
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

    // Vista previa + nombre
    RowLayout {
        Layout.fillWidth: true
        spacing: 12
        Ajolote {
            implicitWidth: 92; implicitHeight: 80
            width: 92; height: 80
            animo: "feliz"
            ojos: root.a.ojos
            contorno: root.a.contorno
            animado: !Modo.optimizado
            cuerpo: root.st.colorCuerpo
            branquias: root.st.colorBranquias
            mejillas: root.st.colorMejillas
            colorOjos: root.st.colorOjos
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Titulo { text: "Nombre" }
            ToolbarTextField {
                id: nombre
                Layout.fillWidth: true
                Layout.fillHeight: false
                implicitHeight: 34
                colBackground: Appearance.colors.colLayer1
                text: root.a.nombre
                maximumLength: 16
                onEditingFinished: if (text.trim()) root.st.ajustar("nombre", text.trim())
            }
        }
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
        StyledText { text: "Branquias"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
        Tono {
            id: tonoBranquias
            luz: 0.6
            valor: Math.max(0, Qt.color(root.a.branquias).hslHue)
            onSoltado: v => root.st.ajustar("branquias", Qt.hsla(v, 0.72, 0.6, 1).toString())
        }
    }

    Titulo { text: "Ojos" }
    Opciones {
        opciones: [["pixel", "Pixel"], ["redondos", "Redondos"], ["brillantes", "Brillantes"]]
        valor: root.a.ojos
        onElegido: v => root.st.ajustar("ojos", v)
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
        valor: root.a.tipoHilo
        onElegido: v => root.st.ajustar("tipoHilo", v)
    }
    StyledSlider {
        id: largo
        visible: root.a.tipoHilo !== "ninguno"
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
    Interruptor { texto: "Seguir el mouse con la mirada"; clave: "seguirMouse" }
    Interruptor { texto: "Bailar con la música"; clave: "musica" }
    Interruptor { texto: "Sudar si la laptop se calienta y cansarse con poca batería"; clave: "sistema" }
    Interruptor { texto: "Sorprenderse con las notificaciones (también las del celular)"; clave: "avisos" }
    Interruptor { texto: "Festividades y antojos (café de olla, taco, chela del viernes, Día de Muertos…)"; clave: "festividades" }
    Interruptor { texto: "Dormir de 1 a 6 de la mañana"; clave: "dormir" }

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
