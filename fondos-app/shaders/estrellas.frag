#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float tiempo;      // segundos
    vec2 res;          // tamaño en píxeles
    vec2 raton;        // posición del ratón en píxeles (sobre el escritorio)
    float cerca;       // 1 si el ratón está sobre el escritorio, baja a 0 al salir
    vec4 color1;       // primario del tema de end-4
    vec4 color2;       // terciario
    vec4 fondo;        // fondo del tema
};
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ruido(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 5; i++) { v += a * ruido(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; }
    return v;
}
// Estrellas: campo de estrellas en capas con paralaje según el ratón y una nebulosa del color del tema.
float estrellas(vec2 p, float escala, float semilla) {
    vec2 g = p * escala;
    vec2 i = floor(g), f = fract(g) - 0.5;
    float h = hash(i + semilla);
    vec2 o = vec2(hash(i + 3.1 + semilla), hash(i + 7.7 + semilla)) - 0.5;
    float d = length(f - o * 0.7);
    float tam = 0.03 + 0.05 * h;
    float titila = 0.6 + 0.4 * sin(tiempo * (1.0 + 3.0 * h) + h * 40.0);
    return step(0.86, h) * smoothstep(tam, 0.0, d) * titila;
}
void main() {
    vec2 uv = (qt_TexCoord0 * res - 0.5 * res) / res.y;
    vec2 m = (raton - 0.5 * res) / res.y * cerca;
    vec3 col = fondo.rgb * 0.08;
    float n = fbm(uv * 1.5 + vec2(tiempo * 0.01, 0.0) - m * 0.05);
    col += mix(color1.rgb, color2.rgb, n) * pow(n, 3.0) * 0.9;
    for (int k = 0; k < 4; k++) {
        float fk = float(k);
        vec2 p = uv - m * (0.02 + 0.05 * fk) + vec2(tiempo * 0.004 * (fk + 1.0), 0.0);
        col += vec3(0.85, 0.9, 1.0) * estrellas(p, 18.0 + fk * 14.0, fk * 13.0) * (1.0 - fk * 0.18);
    }
    fragColor = vec4(col, 1.0) * qt_Opacity;
}
