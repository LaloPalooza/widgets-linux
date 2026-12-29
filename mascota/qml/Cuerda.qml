import QtQuick

// Física de la mascota: la misma de android/…/Cuerda.kt (ahí están las pruebas). Medidas en px y segundos, con (0, 0) en
// el clavo y +y hacia abajo. 1) el peso cuelga de un hilo elástico que solo jala; 2) el cuerpo es otro péndulo colgado de
// la anilla, con su propia inercia; 3) las partes sueltas van con resorte.
QtObject {
    id: c
    property real largo: 60
    property real aire: 0.75                    // freno del aire
    readonly property real g: 2600

    // Lo que lee el dibujo: cambia una vez por cuadro, no en cada paso
    property real x: 0
    property real y: 0
    property real giro: 0                       // radianes; + = los pies hacia la derecha
    property real mece: 0
    property real estira: 0
    property real cae: 0
    property var hilo: []                       // puntos [x, y] del hilo que se ve
    property bool quieta: true

    property var e: ({ x: 0, y: 2, vx: 0, vy: 0, giro: 0, vGiro: 0, mece: 0, vMece: 0, estira: 0, vEstira: 0, cae: 0, viento: 0,
                       resto: 0, calma: 0, px: [], py: [], ax: [], ay: [] })
    readonly property int puntos: 9

    function despertar() { e.calma = 0; quieta = false }
    function empujar(vx, vy, giro) { e.vx += vx; e.vy += vy || 0; e.vGiro += giro || 0; despertar() }
    function soplar(v) { e.viento = v; despertar() }
    function soltarDesde(x, y) {
        Object.assign(e, { x: x, y: y, vx: 0, vy: 0, giro: 0, vGiro: Math.random() * 3 - 1.5, mece: 0, vMece: 0, estira: 0, vEstira: 0 })
        for (let i = 0; i < puntos; i++) { e.px[i] = e.ax[i] = x * i / (puntos - 1); e.py[i] = e.ay[i] = y * i / (puntos - 1) }
        despertar(); publicar()
    }
    function publicar() {
        x = e.x; y = e.y; giro = e.giro; mece = e.mece; estira = e.estira; cae = e.cae
        const l = []
        for (let i = 0; i < puntos; i++) l.push([e.px[i], e.py[i]])
        hilo = l
    }
    // (mx, my) = a dónde la jala el mouse, o NaN
    function avanzar(dt, mx, my) {
        e.resto += Math.min(dt, 0.05)
        while (e.resto >= 1 / 240) { e.resto -= 1 / 240; paso(1 / 240, mx, my) }
        const calma = Math.abs(e.vx) + Math.abs(e.vy) < 1.2 && Math.abs(e.vGiro) < 0.02 && Math.abs(e.vMece) < 0.02
            && Math.abs(e.mece) < 0.01 && Math.abs(e.viento) < 1 && isNaN(mx)
        e.calma = calma ? e.calma + 1 : 0
        if (e.calma > 24) quieta = true
        publicar()
    }
    function limite(v, a, b) { return Math.max(a, Math.min(b, v)) }
    function paso(h, mx, my) {
        let ax = e.viento, ay = g
        e.viento *= Math.exp(-h * 1.6)
        const d = Math.max(0.01, Math.hypot(e.x, e.y)), ux = e.x / d, uy = e.y / d
        if (d > largo) {                        // el hilo solo jala, nunca empuja
            const t = 900 * (d - largo) + 13 * (e.vx * ux + e.vy * uy)
            if (t > 0) { ax -= ux * t; ay -= uy * t }
        }
        if (!isNaN(mx)) { ax += (mx - e.x) * 2200 - e.vx * 80; ay += (my - e.y) * 2200 - e.vy * 80 }
        const sx = -ax, sy = g - ay             // lo que siente el cuerpo: gravedad menos su aceleración
        const f = Math.exp(-aire * h)
        e.vx = (e.vx + ax * h) * f; e.vy = (e.vy + ay * h) * f
        e.x += e.vx * h; e.y += e.vy * h
        const s = Math.min(3 * g, Math.hypot(sx, sy))
        let dif = e.giro - (s > 1 ? Math.atan2(sx, sy) : e.giro)
        while (dif > Math.PI) dif -= 2 * Math.PI
        while (dif < -Math.PI) dif += 2 * Math.PI
        e.vGiro = limite(e.vGiro + (-(s / 34) * Math.sin(dif) - 3.4 * e.vGiro - 6 * e.giro) * h, -22, 22)
        e.giro += e.vGiro * h
        const meta = limite(e.vx / 380 + e.vGiro * 0.14, -1.3, 1.3)
        e.vMece += ((meta - e.mece) * 170 - e.vMece * 7.5) * h
        e.mece = limite(e.mece + e.vMece * h, -1.6, 1.6)
        e.vEstira += ((limite((s / g - 1) * 0.05, -0.06, 0.09) - e.estira) * 420 - e.vEstira * 15) * h
        e.estira += e.vEstira * h
        e.cae += (limite(e.vy / 520, -1, 1) - e.cae) * 9 * h
        // el hilo que se ve: puntos ligeros entre el clavo y la anilla; flojo, se curva
        const n = puntos - 1, X = e.px, Y = e.py
        for (let i = 1; i < n; i++) {
            const nx = X[i] + (X[i] - e.ax[i]) * 0.985, ny = Y[i] + (Y[i] - e.ay[i]) * 0.985 + g * h * h
            e.ax[i] = X[i]; e.ay[i] = Y[i]; X[i] = nx; Y[i] = ny
        }
        X[0] = 0; Y[0] = 0; X[n] = e.x; Y[n] = e.y
        const seg = Math.max(largo, d) / n
        for (let k = 0; k < 6; k++) for (let i = 0; i < n; i++) {
            const ex = X[i + 1] - X[i], ey = Y[i + 1] - Y[i], l = Math.max(0.001, Math.hypot(ex, ey))
            if (l <= seg) continue
            const q = (l - seg) / l, a = i === 0 ? 0 : i === n - 1 ? 1 : 0.5
            X[i] += ex * q * a; Y[i] += ey * q * a
            X[i + 1] -= ex * q * (1 - a); Y[i + 1] -= ey * q * (1 - a)
        }
    }
}
