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
// Fluido: tinta en movimiento (ruido deformado) que gira alrededor del ratón.
void main() {
    vec2 uv = qt_TexCoord0 * res / res.y;
    vec2 m = raton / res.y;
    float t = tiempo * 0.05;
    vec2 d = uv - m;
    float r = length(d);
    float giro = cerca * 2.2 * exp(-r * 4.0);
    float s = sin(giro), c = cos(giro);
    vec2 p = m + mat2(c, -s, s, c) * d;
    vec2 q = vec2(fbm(p * 2.0 + t), fbm(p * 2.0 + vec2(5.2, 1.3) - t));
    vec2 w = vec2(fbm(p * 2.0 + 4.0 * q + vec2(1.7, 9.2) + t * 1.5), fbm(p * 2.0 + 4.0 * q + vec2(8.3, 2.8) - t));
    float f = fbm(p * 2.0 + 4.0 * w);
    vec3 col = mix(fondo.rgb * 0.1, color1.rgb, smoothstep(0.2, 0.8, f));
    col = mix(col, color2.rgb, smoothstep(0.5, 1.0, length(q)) * 0.7);
    col *= 0.6 + 0.6 * f;
    fragColor = vec4(col, 1.0) * qt_Opacity;
}
