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
// Ondas: superficie de agua del color del tema; el ratón deja ondas que se expanden.
void main() {
    vec2 uv = qt_TexCoord0 * res / res.y;
    vec2 m = raton / res.y;
    float t = tiempo;
    float h = 0.0;
    h += 0.5 * sin(uv.x * 6.0 + t * 0.7) * sin(uv.y * 5.0 - t * 0.5);
    h += 0.3 * fbm(uv * 3.0 + vec2(t * 0.05, -t * 0.04));
    float r = length(uv - m);
    h += cerca * 0.8 * sin(r * 60.0 - t * 6.0) * exp(-r * 6.0);
    float luz = 0.5 + 0.5 * h;
    vec3 col = mix(fondo.rgb * 0.12, color1.rgb, luz);
    col += pow(max(luz, 0.0), 8.0) * mix(color2.rgb, vec3(1.0), 0.6) * 0.6;
    fragColor = vec4(col, 1.0) * qt_Opacity;
}
