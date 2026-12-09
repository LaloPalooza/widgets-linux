#version 440
// Ola de la barra dibujada en la GPU (antes: Shape con un camino SVG rehecho en la CPU en cada cuadro).
// Misma forma: curvas de Bézier entre puntos con controles en el punto medio horizontal.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 res;          // tamaño en píxeles
    float cuantos;     // puntos usados (2..36)
    float abajo;       // 1 si la barra está abajo (la ola sube)
    vec4 tinta;
    vec4 p0; vec4 p1; vec4 p2; vec4 p3; vec4 p4; vec4 p5; vec4 p6; vec4 p7; vec4 p8;   // profundidad 0..1, 4 puntos por vec4
};

float punto(int i) {
    vec4 q[9] = vec4[9](p0, p1, p2, p3, p4, p5, p6, p7, p8);
    return q[i / 4][i - (i / 4) * 4];
}

void main() {
    float n = cuantos - 1.0;
    float u = qt_TexCoord0.x * n;                 // posición en "segmentos"
    int i = int(min(floor(u), n - 1.0));
    float s = u - float(i);                       // 0..1 dentro del segmento
    // x(t) = 1.5 t (1 - t) + t^3 (controles en el medio): invertir con Newton para hallar t
    float t = s;
    for (int k = 0; k < 4; k++) {
        float f = 1.5 * t * (1.0 - t) + t * t * t - s;
        float d = 1.5 - 3.0 * t + 3.0 * t * t;
        t = clamp(t - f / max(d, 0.05), 0.0, 1.0);
    }
    float a = punto(i), b = punto(i + 1);
    float prof = a + (b - a) * t * t * (3.0 - 2.0 * t);          // y(t) de la misma Bézier
    float y = abajo > 0.5 ? 1.0 - qt_TexCoord0.y : qt_TexCoord0.y;  // distancia desde la barra, 0..1
    float px = (prof - y) * res.y;                                 // en píxeles, para suavizar el borde
    float cubre = clamp(px + 0.5, 0.0, 1.0);
    fragColor = tinta * cubre * qt_Opacity;
}
