package mx.lalo.capa

/** Algo puesto en el escritorio: app, carpeta (sección), widget de la capa o widget de Android. */
data class Cosa(
    val id: Long, val tipo: String, val clave: String = "", val nombre: String = "", val apps: List<String> = emptyList(),
    val x: Int = 0, val y: Int = 0, val w: Int = 1, val h: Int = 1,
) {
    val esApp get() = tipo == "app"
    val esCarpeta get() = tipo == "carpeta"
    val esWidget get() = tipo == "widget" || tipo == "android"
    fun cubre(cx: Int, cy: Int) = cx in x until x + w && cy in y until y + h
    fun choca(o: Cosa) = x < o.x + o.w && o.x < x + w && y < o.y + o.h && o.y < y + h
}

data class Estado(val paginas: List<List<Cosa>> = listOf(emptyList()), val dock: List<Cosa> = emptyList()) {
    val todas get() = paginas.flatten() + dock
    fun sin(id: Long) = Estado(paginas.map { p -> p.filter { it.id != id } }, dock.filter { it.id != id })
    fun con(pag: Int, c: Cosa) = copy(paginas = paginas.mapIndexed { i, p -> if (i == pag) p + c else p })
    fun cambiar(id: Long, f: (Cosa) -> Cosa) =
        Estado(paginas.map { p -> p.map { if (it.id == id) f(it) else it } }, dock.map { if (it.id == id) f(it) else it })
    fun paginaDe(id: Long) = paginas.indexOfFirst { p -> p.any { it.id == id } }
    val idNuevo get() = (todas.maxOfOrNull { it.id } ?: 0L) + 1
}

/** Reglas del acomodo (sin nada de Android: se prueban en RejillaTest). */
object Rejilla {
    const val COLS = 5
    const val FILAS = 6
    const val DOCK = 5

    fun cabe(lista: List<Cosa>, c: Cosa) =
        c.x >= 0 && c.y >= 0 && c.x + c.w <= COLS && c.y + c.h <= FILAS && lista.none { it.id != c.id && it.choca(c) }

    /** Primer hueco (o el más cercano a cx, cy). */
    fun hueco(lista: List<Cosa>, w: Int, h: Int, cx: Int = 0, cy: Int = 0): Pair<Int, Int>? {
        val libres = (0..FILAS - h).flatMap { y -> (0..COLS - w).map { x -> x to y } }
            .filter { (x, y) -> cabe(lista, Cosa(-1, "", x = x, y = y, w = w, h = h)) }
        return libres.minByOrNull { (x, y) -> (y - cy) * (y - cy) * 10 + (x - cx) * (x - cx) }
    }

    /** Pone la cosa donde haya lugar desde la página dada; si no hay, abre una página nueva. */
    fun agregar(e: Estado, c: Cosa, desde: Int = 0): Pair<Estado, Int> {
        for (i in desde.coerceAtLeast(0) until e.paginas.size) hueco(e.paginas[i], c.w, c.h)?.let { (x, y) -> return e.con(i, c.copy(x = x, y = y)) to i }
        return Estado(e.paginas + listOf(listOf(c.copy(x = 0, y = 0))), e.dock) to e.paginas.size
    }

    /** Una entrada por paquete recién instalado que no esté ya en el escritorio, en una carpeta o en el dock. */
    fun nuevas(claves: List<String>, conocidas: Set<String>, e: Estado): List<String> {
        val puestos = e.todas.filter { !it.esWidget }.flatMap { it.apps + it.clave }.map { it.substringBefore('/') }.toSet()
        return claves.distinctBy { it.substringBefore('/') }.filter { it.substringBefore('/').let { p -> p !in conocidas && p !in puestos } }
    }

    /** Pone la cosa exactamente ahí; las que estorban se recorren al hueco más cercano. null = no caben todas. */
    fun empujar(base: Estado, pag: Int, puesta: Cosa): Estado? {
        val (estorban, quietas) = base.paginas[pag].filter { it.id != puesta.id }.partition { it.choca(puesta) }
        val lista = (quietas + puesta).toMutableList()
        estorban.sortedByDescending { it.w * it.h }.forEach { o ->
            val (hx, hy) = hueco(lista, o.w, o.h, o.x, o.y) ?: return null
            lista += o.copy(x = hx, y = hy)
        }
        return base.copy(paginas = base.paginas.mapIndexed { i, p -> if (i == pag) lista.toList() else p })
    }

    /** Dentro de una carpeta: la app pasa al lugar a y las de en medio se recorren. */
    fun mover(l: List<String>, clave: String, a: Int): List<String> =
        if (clave !in l) l else (l - clave).toMutableList().apply { add(a.coerceIn(0, size), clave) }

    private fun juntar(encima: Cosa, c: Cosa, nombre: String) = when {
        encima.esCarpeta -> encima.copy(apps = (encima.apps + c.clave).distinct())
        else -> encima.copy(tipo = "carpeta", clave = "", nombre = nombre, apps = listOf(encima.clave, c.clave).distinct())
    }

    /** Soltar en una celda: app sobre app o carpeta = se juntan; si no cabe, el hueco más cercano. null = no se puede. */
    fun soltar(e: Estado, c: Cosa, pag: Int, x: Int, y: Int, nombre: String = "Carpeta", centro: Boolean = true): Estado? {
        if (pag !in e.paginas.indices) return null
        val encima = e.paginas[pag].find { it.id != c.id && it.cubre(x, y) }
        val base = e.sin(c.id)
        if (centro && encima != null && c.esApp && (encima.esApp || encima.esCarpeta))
            return if (encima.clave == c.clave && encima.esApp) base else base.cambiar(encima.id) { juntar(it, c, nombre) }
        val puesta = c.copy(x = x.coerceIn(0, COLS - c.w), y = y.coerceIn(0, FILAS - c.h))
        empujar(base, pag, puesta)?.let { return it }
        val (hx, hy) = hueco(base.paginas[pag], c.w, c.h, puesta.x, puesta.y) ?: return null
        return base.con(pag, c.copy(x = hx, y = hy))
    }

    /** Soltar en el dock. Lleno: cambia de lugar con la que estaba ahí. */
    fun soltarEnDock(e: Estado, c: Cosa, indice: Int, sobre: Boolean, nombre: String = "Carpeta"): Estado? {
        if (c.esWidget) return null
        val yaEsta = e.dock.any { it.id == c.id }
        val base = e.sin(c.id)
        val encima = e.dock.getOrNull(indice)?.takeIf { it.id != c.id }
        if (sobre && !yaEsta && encima != null && c.esApp && encima.esCarpeta) return base.cambiar(encima.id) { juntar(it, c, nombre) }
        val limpia = c.copy(x = 0, y = 0, w = 1, h = 1)
        if (base.dock.size < DOCK) return base.copy(dock = base.dock.toMutableList().apply { add(indice.coerceIn(0, size), limpia) })
        if (encima == null) return null
        val origen = e.paginaDe(c.id)
        val r = base.sin(encima.id).let { b -> b.copy(dock = b.dock.toMutableList().apply { add(indice.coerceIn(0, size), limpia) }) }
        return if (origen >= 0) r.con(origen, encima.copy(x = c.x, y = c.y)) else agregar(r, encima).first
    }

    /** Estirar desde una esquina (sx, sy = -1 o 1) hasta la celda (cx, cy); la esquina contraria no se mueve. Empuja a las vecinas. */
    fun estirar(e: Estado, id: Long, sx: Int, sy: Int, cx: Int, cy: Int): Estado? {
        val pag = e.paginaDe(id); if (pag < 0) return null
        val c = e.paginas[pag].first { it.id == id }
        val x = cx.coerceIn(0, COLS - 1); val y = cy.coerceIn(0, FILAS - 1)
        val x0 = if (sx < 0) minOf(x, c.x + c.w - 1) else c.x; val x1 = if (sx < 0) c.x + c.w - 1 else maxOf(x, c.x)
        val y0 = if (sy < 0) minOf(y, c.y + c.h - 1) else c.y; val y1 = if (sy < 0) c.y + c.h - 1 else maxOf(y, c.y)
        var w = x1 - x0 + 1; var h = y1 - y0 + 1
        // una app crece pareja y hasta 2x2 (más grande el icono se ve borroso)
        if (c.esApp) { val m = maxOf(w, h).coerceAtMost(2); w = m; h = m }
        val n = c.copy(x = if (sx < 0) c.x + c.w - w else x0, y = if (sy < 0) c.y + c.h - h else y0, w = w, h = h)
        if (n.x < 0 || n.y < 0 || n.x + n.w > COLS || n.y + n.h > FILAS) return null
        return empujar(e, pag, n)
    }
}

/** Secciones: a qué carpeta va cada app, por su paquete y nombre (y si no, por la categoría que declara). */
object Secciones {
    private val REGLAS = listOf(
        "Juegos" to listOf("game", "terraria", "stardew", "steam", "geforcenow", "roblox", "minecraft", "supercell", "xbox", "playstation", "epicgames", "embercraft", "riot"),
        "IA" to listOf("openai", "anthropic", "claude", "chatgpt", "gemini", "bard", "copilot", "perplexity", "deepseek", "grok", "mistral", "poe.", "character.ai", "amuse"),
        "Finanzas" to listOf("bank", "banco", "bbva", "banamex", "banorte", "santander", "hsbc", "openbank", "nubank", "nu.production", "mercadopago", "paypal", "wallet", "walletnfcrel", "binance", "bitso", "klar", "stori.", "spinbyoxxo", "gbm", "finan"),
        "Compras" to listOf("amazon.mshop", "amazon.mexico", "mercadolibre", "aliexpress", "shein", "temu", "ebay", "walmart", "liverpool", "coppel", "rappi", "ubereats", "didi.global.food", ".shop"),
        "Música" to listOf("spotify", "music", "musica", "soundcloud", "deezer", "tidal", "shazam", "yousician", "earmaster", "nagham", "audio", "bandlab", "guitar", "piano", "podcast"),
        "Video" to listOf("youtube", "netflix", "disney", "hbomax", "hbo.", "wbd.stream", "primevideo", "avod", "vix", "twitch", "crunchyroll", "vlc", "plex", "videoplayer", "himovie", "tubi"),
        "Social" to listOf("facebook", "instagram", "whatsapp", "telegram", "twitter", "tiktok", "musically", "snapchat", "pinterest", "reddit", "discord", "linkedin", "threads", "messenger", "bereal", "tumblr", "signal"),
        "Foto" to listOf("photo", "foto", "gallery", "galeria", "camera", "lightroom", "snapseed", "picsart", "canva", "filmora", "capcut", "inshot", "vsco", "remini", "adobe"),
        "Correo" to listOf("android.gm", "outlook", "mail", "proton.android.mail"),
        "Nube" to listOf("drive", "dropbox", "onedrive", "skydrive", "mega.privacy", "nextcloud", "icloud", "apps.docs", "terabox", "cloud"),
        "Seguridad" to listOf("authenticator", "bitwarden", "1password", "vpn", "tailscale", "security", "seguridad", "antivirus", "keepass", "authy", "systemmanager"),
        "Educación" to listOf("platzi", "duolingo", "anki", "coursera", "udemy", "khan", "learn", "classroom", "moodle", "photomath", "wolfram", "educa", "brilliant"),
        "Trabajo" to listOf("teams", "slack", "zoom", "notion", "trello", "office", "word", "excel", "powerpoint", "docs.editors", "github", "asana", "jira", "meetings", "rdc", "termux"),
        "Viajes" to listOf("maps", "waze", "uber", "didi", "cabify", "airbnb", "booking", "volaris", "aeromexico", "moovit", "indrive"),
        "Google" to listOf("com.google.android", "com.android.vending", "com.android.chrome"),
    )
    private val CATEGORIA = mapOf(0 to "Juegos", 1 to "Música", 2 to "Video", 3 to "Foto", 4 to "Social", 5 to "Noticias", 6 to "Viajes", 7 to "Trabajo")
    val NOMBRES = REGLAS.map { it.first } + listOf("Noticias", "Herramientas")
    /** Orden en el escritorio: primero lo que Lalo tiene arriba. */
    val ORDEN = listOf("Social", "Foto", "IA", "Música", "Finanzas", "Nube", "Juegos", "Correo", "Google", "Seguridad", "Trabajo", "Educación", "Video", "Compras", "Viajes", "Noticias", "Herramientas")

    fun de(paquete: String, nombre: String, categoria: Int = -1): String {
        val p = paquete.lowercase(); val n = nombre.lowercase()
        // Correo, nube, fotos y video de Google van a su sección, no a «Google» (que es la última regla)
        REGLAS.forEach { (s, claves) -> if (claves.any { p.contains(it) || (it.length > 4 && n.contains(it)) }) return s }
        return CATEGORIA[categoria] ?: "Herramientas"
    }
}
