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
// Aurora: cortinas de luz con los colores del tema; se iluminan y se apartan alrededor del ratón.
void main() {
    vec2 px = qt_TexCoord0 * res;
    vec2 uv = px / res.y;
    vec2 m = raton / res.y;
    float t = tiempo * 0.08;
    vec3 col = fondo.rgb * 0.06;
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        float y = 0.35 + 0.12 * fi + 0.10 * sin(uv.x * (1.3 + fi * 0.4) + t * (3.0 + fi)) + 0.08 * fbm(vec2(uv.x * 1.5 + t * 2.0, fi));
        float d = uv.y - y;
        float empuje = cerca * 0.12 * exp(-12.0 * dot(uv - m, uv - m));
        d += empuje * sign(d + 1e-4);
        float banda = exp(-d * d * 90.0) + 0.35 * exp(-max(d, 0.0) * 6.0) * step(0.0, d) * 0.4;
        vec3 c = mix(color1.rgb, color2.rgb, 0.5 + 0.5 * sin(fi * 1.7 + uv.x * 2.0 + t * 4.0));
        col += c * banda * (0.55 - fi * 0.08);
    }
    float brillo = cerca * 0.25 * exp(-30.0 * dot(uv - m, uv - m));
    col += mix(color1.rgb, vec3(1.0), 0.5) * brillo;
    col += vec3(hash(floor(px * 0.5)) > 0.9985 ? 0.6 : 0.0) * (1.0 - qt_TexCoord0.y);
    fragColor = vec4(col, 1.0) * qt_Opacity;
}
