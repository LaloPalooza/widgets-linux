import QtQuick
import QtQuick.Shapes

// Comida o adorno del catálogo compartido (mascota-catalogo.json): capas [color, trazo SVG, grosor], 40 de alto.
Item {
    id: root
    property var capas: []
    Repeater {
        model: root.capas
        delegate: Shape {
            id: s
            required property var modelData
            preferredRendererType: Shape.CurveRenderer
            transform: Scale { xScale: root.height / 40; yScale: root.height / 40 }
            ShapePath {
                fillColor: s.modelData.length > 2 ? "transparent" : s.modelData[0]
                strokeColor: s.modelData.length > 2 ? s.modelData[0] : "transparent"
                strokeWidth: s.modelData.length > 2 ? s.modelData[2] : -1
                capStyle: ShapePath.RoundCap
                joinStyle: ShapePath.RoundJoin
                PathSvg { path: s.modelData[1] }
            }
        }
    }
}
