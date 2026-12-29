pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.mascota
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell.Widgets

// Casa de la mascota: se le da de comer, se baña, se duerme, repite lo que dices, juega y se decora (Casa.kt en Android).
Item {
    id: root

    readonly property var st: MascotaState
    readonly property var v: st.vida
    property string modo: "comer"
    property string juego: ""
    property var lleva: null                       // comida en el mouse
    property point llevaEn: Qt.point(0, 0)
    readonly property bool cerca: lleva !== null && sobre(llevaEn)
    readonly property string animoFijo: cerca ? "sorpresa" : st.eco === "oyendo" ? "escucha" : st.eco === "hablando" ? "comiendo" : ""

    function sobre(p) {
        const q = mascota.mapFromItem(root, p.x, p.y)
        return q.x > -25 && q.x < mascota.width + 25 && q.y > -25 && q.y < mascota.height + 25
    }
    function despierta() { if (st.dormida) st.vivir("luz", "on") }
    function dar(id) { despierta(); st.vivir("dar", id, st.personaje) }

    component Accion: ColumnLayout {
        id: ac
        property string simbolo
        property string texto
        property bool activo
        signal tocado()
        spacing: 2
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.maximumWidth: 999
        RippleButton {
            Layout.alignment: Qt.AlignHCenter
            implicitWidth: 38; implicitHeight: 38
            buttonRadius: 19
            colBackground: ac.activo ? Appearance.colors.colPrimary : Appearance.colors.colLayer2
            colBackgroundHover: ac.activo ? Appearance.colors.colPrimaryHover : Appearance.colors.colLayer2Hover
            onClicked: ac.tocado()
            contentItem: MaterialSymbol {
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                text: ac.simbolo; iconSize: 20; fill: ac.activo ? 1 : 0
                color: ac.activo ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1
            }
        }
        StyledText { Layout.alignment: Qt.AlignHCenter; text: ac.texto; font.pixelSize: Appearance.font.pixelSize.smallest; color: Appearance.colors.colOnLayer0 }
    }
    component Nota: StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }

    RowLayout {
        anchors.fill: parent
        visible: root.juego === ""
        spacing: 12

        // ---------- escena ----------
        ClippingRectangle {
            id: marco
            Layout.preferredWidth: 300
            Layout.fillHeight: true
            radius: Appearance.rounding.normal
            color: "transparent"

            FondoCasa { anchors.fill: parent; animado: !Modo.optimizado }
            Dibujo {
                visible: capas.length > 0
                anchors.horizontalCenter: parent.horizontalCenter
                width: height * 3; height: 92
                capas: root.st.adorno("arriba")
            }
            Dibujo { anchors { left: parent.left; bottom: parent.bottom; margins: 10 } width: 78; height: 78; capas: root.st.adorno("izq") }
            Dibujo { anchors { right: parent.right; bottom: parent.bottom; margins: 10 } width: 78; height: 78; capas: root.st.adorno("der") }
            Rectangle {
                visible: root.st.arana
                x: marco.width / 2 - 0.7; width: 1.4; height: mascota.y + 6
                color: Qt.rgba(1, 1, 1, 0.9)
            }

            Item {
                id: mascota
                property real flota: 0
                property real brinco: 0
                x: (marco.width - width) / 2; y: 96 + brinco + flota * 5
                width: 150; height: 130
                SequentialAnimation on flota {
                    running: root.visible && !Modo.optimizado
                    loops: Animation.Infinite
                    NumberAnimation { from: -1; to: 1; duration: 2300; easing.type: Easing.InOutSine }
                    NumberAnimation { from: 1; to: -1; duration: 2300; easing.type: Easing.InOutSine }
                }
                SequentialAnimation {
                    id: salto
                    NumberAnimation { target: mascota; property: "brinco"; to: -46; duration: 170; easing.type: Easing.OutQuad }
                    NumberAnimation { target: mascota; property: "brinco"; to: 0; duration: 420; easing.type: Easing.OutBounce }
                }
                SequentialAnimation {
                    id: cosquillas
                    loops: 2
                    NumberAnimation { target: dibujo; property: "rotation"; to: 7; duration: 70 }
                    NumberAnimation { target: dibujo; property: "rotation"; to: -7; duration: 70 }
                    onFinished: dibujo.rotation = 0
                }
                NumberAnimation { id: empujon; target: dibujo; property: "rotation"; to: 0; duration: 600; easing.type: Easing.OutElastic }

                Ajolote {
                    id: dibujo
                    anchors.fill: parent
                    anilla: false
                    animo: root.animoFijo || (espuma.count > 0 ? "feliz" : root.st.animo)
                    accesorio: root.st.accesorio
                    personaje: root.st.personaje
                    ojos: root.st.ojos
                    contorno: root.st.ajustes.contorno
                    animado: !Modo.optimizado
                    cuerpo: root.st.colorCuerpo
                    branquias: root.st.colorBranquias
                    mejillas: root.st.colorMejillas
                    colorOjos: root.st.colorOjos
                    mirada: root.lleva !== null || mano.containsMouse ? root.mira() : Qt.point(0, 0.1)
                }
                Repeater {
                    model: ListModel { id: espuma }
                    delegate: Rectangle {
                        required property real px
                        required property real py
                        required property int index
                        readonly property real r: 8.5 + index * 7 % 6 * 1.25
                        x: px - r; y: py - r; width: 2 * r; height: 2 * r; radius: r
                        color: Qt.rgba(1, 1, 1, 0.82)
                        border.width: 1; border.color: Qt.rgba(0.49, 0.83, 0.99, 0.6)
                    }
                }
                Timer { id: enjuagar; interval: 700; onTriggered: { espuma.clear(); root.modo = "comer" } }

                MouseArea {
                    id: mano
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    property real camino: 0
                    property real ux: 0
                    property real uy: 0
                    property var golpes: []
                    onPressed: mouse => { camino = 0; ux = mouse.x; uy = mouse.y }
                    onPositionChanged: mouse => {
                        if (!pressed) return
                        const paso = Math.hypot(mouse.x - ux, mouse.y - uy)
                        if (root.modo === "banar") {
                            camino += paso; if (paso < 11 && espuma.count) { return }
                            const n = Math.max(1, Math.floor(paso / 11)), ax = ux, ay = uy      // rellena el trazo: rápido o lento, la misma espuma
                            ux = mouse.x; uy = mouse.y
                            const lleno = espuma.count >= 34
                            for (let k = 1; k <= n && espuma.count < 34; k++) {
                                const qx = ax + (ux - ax) * k / n, qy = ay + (uy - ay) * k / n
                                if (qx >= 0 && qy >= 0 && qx <= width && qy <= height) espuma.append({ px: qx, py: qy })
                            }
                            if (!lleno && espuma.count === 34) { root.st.sentir("festeja", 2600); root.st.decirGlobo("¡Rechinando de limpio!", 3000); root.st.vivir("bano"); enjuagar.restart() }
                            return
                        }
                        camino += paso; ux = mouse.x; uy = mouse.y
                        if (camino > 75 && !root.st.dormida) { camino = 19; root.st.sentir("enamorado", 1600); root.st.acariciar() }
                    }
                    onClicked: mouse => { if (camino < 17 && root.modo !== "banar") tocar(mouse.x / width * 120, mouse.y / height * 104) }
                    // Cada parte reacciona distinto (mismas zonas que en Android)
                    function tocar(x, y) {
                        const st = root.st
                        if (st.dormida) return st.decirGlobo("Zzz… prende la luz para despertarme", 2500)
                        const k = st.arana ? 0.86 : 0.78, ex = (st.arana ? 20 : 25) * k, ey = (st.arana ? 43 : 46) * k, px = Math.abs(x - 60)
                        const zona = Math.abs(px - ex) < 8 && Math.abs(y - ey) < 8 ? "ojo" : y < 76 * k ? "cabeza" : y < 98 * k ? "panza" : "patas"
                        const ya = Date.now()
                        golpes = [...golpes, [zona, ya]].filter(g => ya - g[1] < 1800)
                        const n = golpes.filter(g => g[0] === zona).length
                        if (zona === "panza") cosquillas.restart()
                        else { dibujo.rotation = x < 60 ? 12 : -12; empujon.restart() }
                        if (zona === "ojo") { st.sentir("enojado", 1300); st.decirGlobo("¡Mi ojo!", 1800); st.vivir("rasgo", "grunon") }
                        else if (zona === "panza" && n >= 4) { golpes = []; st.sentir("festeja", 2500); st.decirGlobo("¡Ja, ja, ja! ¡Ya, me haces cosquillas!", 2500); st.vivir("rasgo", "jugueton"); st.acariciar() }
                        else if (zona === "panza") { st.sentir("feliz", 1200); st.decirGlobo("¡Ji, ji!", 1200) }
                        else if (zona === "patas") { st.sentir("feliz", 1000); salto.restart() }
                        else if (n >= 5) { golpes = []; st.sentir("mareado", 2600); st.decirGlobo("¡Ay, todo me da vueltas!", 2500); st.vivir("rasgo", "grunon", "2") }
                        else if (st.personalidad === "grunon") { st.sentir("enojado", 1200); st.decirGlobo("¡Déjame!", 1500) }
                        else { st.sentir("sorpresa", 900); st.decirGlobo("¡Ey!", 1000) }
                    }
                }
            }
            Dibujo { x: marco.width / 2 - 81; anchors { bottom: parent.bottom; bottomMargin: 6 } width: 44; height: 44; capas: root.st.adorno("piso") }
            Rectangle {
                anchors.fill: parent
                visible: root.st.dormida
                color: Qt.rgba(0.043, 0.063, 0.19, 0.62)
                MouseArea { anchors.fill: parent; onClicked: root.st.decirGlobo("Zzz… prende la luz para despertarme", 2500) }
            }
            Rectangle {
                visible: root.st.globo !== ""
                anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 10 }
                width: Math.min(marco.width - 24, dicho.implicitWidth + 24); height: dicho.implicitHeight + 12
                radius: 13
                color: Appearance.m3colors.m3surface
                StyledText {
                    id: dicho
                    anchors.centerIn: parent
                    width: Math.min(implicitWidth, marco.width - 48)
                    wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
                    text: root.st.globo; font.pixelSize: Appearance.font.pixelSize.smaller
                    color: Appearance.m3colors.m3onSurface
                }
            }
        }

        // ---------- cuidados ----------
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8
            StyledText {
                Layout.fillWidth: true
                elide: Text.ElideRight
                font.weight: Font.DemiBold
                color: Appearance.colors.colOnLayer0
                text: root.st.eco === "oyendo" ? "Te escucho… di algo" : root.st.eco === "hablando" ? "«…»" : root.st.leyenda + " · " + root.st.textoPersonalidad
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Repeater {
                    model: [["restaurant", "Comida", "comida"], ["bolt", "Energía", "energia"], ["favorite", "Cariño", "carino"]]
                    delegate: ColumnLayout {
                        id: med
                        required property var modelData
                        readonly property real n: root.st.nivel(modelData[2]) / 100
                        readonly property color tinte: n < 0.25 ? Appearance.m3colors.m3error : Appearance.m3colors.m3primary
                        Layout.fillWidth: true
                        Layout.preferredWidth: 1
                        spacing: 3
                        RowLayout {
                            spacing: 4
                            MaterialSymbol { text: med.modelData[0]; iconSize: 14; fill: 1; color: med.tinte }
                            StyledText { text: med.modelData[1]; font.pixelSize: Appearance.font.pixelSize.smallest; color: Appearance.colors.colSubtext }
                        }
                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 7; radius: 3.5
                            color: Appearance.colors.colLayer2
                            Rectangle { width: Math.max(7, parent.width * med.n); height: 7; radius: 3.5; color: med.tinte; Behavior on width { NumberAnimation { duration: 350; easing.type: Easing.OutCubic } } }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 0
                Accion { simbolo: "restaurant"; texto: "Comer"; activo: root.modo === "comer"; onTocado: root.modo = "comer" }
                Accion { simbolo: "bathtub"; texto: "Bañar"; activo: root.modo === "banar"; onTocado: { root.despierta(); root.modo = "banar" } }
                Accion { simbolo: root.st.dormida ? "light_mode" : "bedtime"; texto: root.st.dormida ? "Prender" : "Dormir"; activo: root.st.dormida
                         onTocado: { root.st.vivir("luz", root.st.dormida ? "on" : "off"); root.modo = "comer" } }
                Accion { simbolo: "mic"; texto: "Repíteme"; activo: root.st.eco !== ""; onTocado: { root.despierta(); root.st.repetir() } }
                Accion { simbolo: "sports_esports"; texto: "Jugar"; activo: root.modo === "jugar"; onTocado: root.modo = "jugar" }
                Accion { simbolo: "potted_plant"; texto: "Adornar"; activo: root.modo === "adornar"; onTocado: root.modo = "adornar" }
            }
            onVisibleChanged: if (!visible) espuma.clear()

            Nota {
                text: root.modo === "comer" ? (Object.keys(root.st.despensa).length ? "Arrástrale la comida a la boca, o tócala." : "Despensa vacía. Gana comida con pendientes, focos, hábitos y juegos.")
                    : root.modo === "banar" ? "Talla a " + root.st.nombre + " con el mouse apretado hasta que quede con mucha espuma."
                    : root.modo === "jugar" ? "Partidas de 30 segundos. Entre más puntos, más comida ganas." : "Toca un adorno para ponerlo o quitarlo."
            }
            GridLayout {
                visible: root.modo === "comer"
                columns: 4
                rowSpacing: 6; columnSpacing: 6
                Repeater {
                    model: root.modo === "comer" ? root.st.catalogo.comidas.filter(x => root.st.despensa[x.id]) : []
                    delegate: Rectangle {
                        id: plato
                        required property var modelData
                        implicitWidth: 64; implicitHeight: 60
                        radius: Appearance.rounding.small
                        color: agarra.containsMouse ? Appearance.colors.colLayer2Hover : Appearance.colors.colLayer2
                        Dibujo { anchors.centerIn: parent; width: 40; height: 40; capas: plato.modelData.capas; opacity: root.lleva === plato.modelData ? 0.3 : 1 }
                        StyledText { anchors { right: parent.right; bottom: parent.bottom; rightMargin: 6; bottomMargin: 2 }
                                     text: root.st.despensa[plato.modelData.id] ?? 0; font.pixelSize: Appearance.font.pixelSize.smaller; font.weight: Font.Bold; color: Appearance.colors.colOnLayer1 }
                        MouseArea {
                            id: agarra
                            anchors.fill: parent
                            hoverEnabled: true
                            preventStealing: true
                            cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                            property point desde
                            property bool movio: false
                            onPressed: mouse => { desde = Qt.point(mouse.x, mouse.y); movio = false }
                            onPositionChanged: mouse => {
                                if (!pressed) return
                                if (Math.hypot(mouse.x - desde.x, mouse.y - desde.y) > 6) movio = true
                                if (movio) { root.llevaEn = mapToItem(root, mouse.x, mouse.y); root.lleva = plato.modelData }
                            }
                            onReleased: { const come = !movio || root.cerca; root.lleva = null; if (come) root.dar(plato.modelData.id) }
                            onCanceled: root.lleva = null
                        }
                        StyledToolTip { text: plato.modelData.nombre; visible: agarra.containsMouse && root.lleva === null }
                    }
                }
            }
            RowLayout {
                visible: root.modo === "jugar"
                spacing: 8
                Repeater {
                    model: [["atrapar", "Atrapar comida", " puntos"], ["columpio", "Columpio", "°"]]
                    delegate: RippleButton {
                        id: bj
                        required property var modelData
                        Layout.fillWidth: true
                        implicitHeight: 58
                        buttonRadius: Appearance.rounding.small
                        colBackground: Appearance.colors.colPrimary
                        colBackgroundHover: Appearance.colors.colPrimaryHover
                        onClicked: { root.despierta(); root.juego = modelData[0] }
                        contentItem: ColumnLayout {
                            spacing: 0
                            StyledText { Layout.leftMargin: 6; text: bj.modelData[1]; font.weight: Font.Bold; color: Appearance.m3colors.m3onPrimary }
                            StyledText { Layout.leftMargin: 6; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.m3colors.m3onPrimary; opacity: 0.8
                                         text: root.v.record?.[bj.modelData[0]] !== undefined ? "Récord: " + root.v.record[bj.modelData[0]] + bj.modelData[2] : "Sin récord" }
                        }
                    }
                }
            }
            Flickable {
                visible: root.modo === "adornar"
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentHeight: cuadricula.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                GridLayout {
                    id: cuadricula
                    width: parent.width
                    columns: 3
                    rowSpacing: 6; columnSpacing: 6
                    Repeater {
                        model: root.modo === "adornar" ? root.st.catalogo.adornos : []
                        delegate: Rectangle {
                            id: ad
                            required property var modelData
                            readonly property bool libre: root.st.desbloqueados.includes(modelData.id)
                            readonly property bool puesto: root.v.casa?.[modelData.lugar]?.id === modelData.id
                            readonly property var pide: Object.entries(modelData.pide)[0] ?? ["", 0]
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            implicitHeight: 92
                            radius: Appearance.rounding.small
                            color: Appearance.colors.colLayer2
                            border.width: puesto ? 2 : 0
                            border.color: Appearance.m3colors.m3primary
                            Dibujo {
                                readonly property real partes: ad.modelData.ancho ?? 1
                                anchors.horizontalCenter: parent.horizontalCenter
                                y: 8 + (38 - height) / 2
                                height: partes > 1 ? 28 : 38; width: height * partes
                                capas: ad.modelData.capas; opacity: ad.libre ? 1 : 0.3
                            }
                            Column {
                                anchors { left: parent.left; right: parent.right; bottom: parent.bottom; bottomMargin: 6; leftMargin: 3; rightMargin: 3 }
                                StyledText { width: parent.width; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight; text: ad.modelData.nombre
                                             font.pixelSize: Appearance.font.pixelSize.smallest; color: Appearance.colors.colOnLayer1 }
                                StyledText { width: parent.width; visible: !ad.libre; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                                             text: root.st.llevas(ad.pide[0]) + "/" + ad.pide[1] + " " + ({ habitos: "hábitos", atrapar: "en Atrapar", columpio: "° Columpio" }[ad.pide[0]] ?? ad.pide[0])
                                             font.pixelSize: Appearance.font.pixelSize.smallest; color: Appearance.colors.colSubtext }
                            }
                            MouseArea {
                                anchors.fill: parent
                                enabled: ad.libre
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.st.vivir("adornar", ad.modelData.lugar, ad.puesto ? "" : ad.modelData.id)
                            }
                        }
                    }
                }
            }
            Item { Layout.fillHeight: true; visible: root.modo !== "adornar" }
        }
    }
    function mira() {
        const p = lleva !== null ? mascota.mapFromItem(root, llevaEn.x, llevaEn.y) : Qt.point(mano.mouseX, mano.mouseY)
        return Qt.point(Math.max(-1, Math.min(1, p.x / mascota.width * 2 - 1)), Math.max(-1, Math.min(1, p.y / mascota.height * 2 - 1)))
    }

    Dibujo { visible: root.lleva !== null; x: root.llevaEn.x - 28; y: root.llevaEn.y - 40; width: 56; height: 56; capas: root.lleva?.capas ?? [] }

    Loader {
        anchors.fill: parent
        active: root.juego !== ""
        sourceComponent: MascotaJuego { cual: root.juego; onSalir: root.juego = "" }
    }
}
