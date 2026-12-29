# Capa de Lalo para Android

Launcher (pantalla de inicio) con la estética y las funciones de la colección de Linux que Android permite.
Kotlin + Jetpack Compose, sin dependencias fuera de AndroidX. Paquete `mx.lalo.capa`, Android 8 o mayor.

## Instalar en el celular
1. En el celular, abrir en el navegador:
   `https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-capa.apk`
   y abrir el archivo descargado (Android pide permitir «instalar apps desconocidas» al navegador la primera vez).
   Desde la laptop, con el cable y la depuración USB: `adb install -r ~/Descargas/lalo-capa.apk`.
2. Al presionar el botón de inicio, elegir «Capa de Lalo» → «Siempre». También: Ajustes de la capa → Permisos →
   «Pantalla de inicio predeterminada». Para volver a la de Honor: Ajustes de Android → Apps → Apps predeterminadas → Inicio.
3. En Ajustes de la capa → Permisos, dar lo que se quiera usar (cada uno es opcional):
   notificaciones, alarmas exactas, acceso a notificaciones (música y sorpresas de Axo) y «todos los archivos»
   (orden de Descargas y vidrio con el fondo propio).

Si Play Protect lo bloquea («Se bloqueó la app para proteger tu dispositivo»), probablemente es por el servicio de accesibilidad en
una app bajada del navegador: pausar Play Protect solo para instalar y **volver a activarlo** al terminar. Puede repetirse al actualizar.

## Actualizaciones
Ajustes de la capa → **Actualizaciones** → «Buscar ahora» e «Instalar» (de fábrica *A mano*; también *Avisar* y *Automáticas*, que instala con wifi y la pantalla
apagada). La primera vez hay que dar «Permitir que la Capa se actualice» (Android: instalar apps desconocidas) y confirmar; después, en Android 12+ puede no
volver a preguntar. No se puede volver a una versión
anterior: un problema se arregla publicando otra, y por eso corre en un proceso aparte (`:novedades`) que sigue vivo aunque el inicio se cierre.
Cómo se publica: `LEEME.md` de la raíz, §19. Prueba en Android de verdad: `pruebas/` y `.github/workflows/android.yml`.

A mano: instalar el APK nuevo encima (los datos se conservan si está firmado con la misma llave; ver «Firma»).

## Qué hay (equivalencias con Linux)
| Linux | Android | Archivo |
|---|---|---|
| Apariencia + Ajustes (`comun/`, `ajustes/`) | Colores del fondo (Material You) o rosa o tono propio; esquema claro/oscuro; una sola transparencia; vidrio con el fondo difuminado; modos normal/optimizado; secciones plegables | `Tema.kt`, `Ajustes.kt`, `Paneles.kt` |
| Barra de end-4 y popups líquidos | Isla alrededor de la cámara (no hay segunda barra): foco, música o cargador; al tocarla se abre. Los paneles escurren de arriba (`FormaLiquida`) | `Isla.kt`, `Principal.kt` |
| Escritorio | Páginas de 5×6 con carpetas por sección, widgets propios y de cualquier app, dock, globitos de notificaciones, deshacer. Las apps recién instaladas se ponen solas en el primer hueco (Ajustes → Pantalla de inicio; con «Deshacer»). Mantener y arrastrar mueve (las demás se recorren; también a la barra de abajo); «Acomodar iconos» mueve con solo pasar el dedo; las esquinas estiran carpetas, widgets y apps (2×2) | `Rejilla.kt` (lógica), `Escritorio.kt`, `Inicio.kt`, `WidgetsAndroid.kt` |
| Menú estilo Windows 11 (`menu/`) | Buscador, ancladas, todas A–Z, anclar/info/desinstalar con pulsación larga, dock | `Menu.kt`, `Apps.kt` |
| Mascota (`mascota/`) | Arañita kawaii (de fábrica) o ajolote (branquias con plumitas, cola con aleta y patitas), se elige en Estilo o con «Elegir mascota» al mantener presionado un hueco; cada uno guarda su nombre y sus ojos; cuelga hacia donde inclines el celular (acelerómetro, solo con el inicio a la vista). Todo lo demás igual: dibujo, péndulo, ánimos, accesorios, panel Hoy/Foco/Pendientes/Rachas/Orden/Estilo, frases en español, avisos, rachas, orden de Descargas con deshacer, dictado por voz | `Ajolote.kt` (cara y accesorios), `Arana.kt` (cuerpo y sensor), `CuerpoAjolote.kt`, `AxoColgado.kt`, `PanelAxo.kt`, `Entender.kt`, `AxoDatos.kt`, `Alarmas.kt`, `Orden.kt` |
| Multimedia + letras (`multimedia/`) | Controles de cualquier app de música (sesiones de medios) y letra sincronizada de lrclib | `Musica.kt` |
| Sistema (`sistema/`) | Página a la izquierda de inicio: teléfono, CPU (velocidad por núcleo), GPU, RAM, batería, salida de audio, red, almacenamiento y apps usadas hoy. Cada tarjeta se ancla a inicio con su tachuela | `Sistema.kt`, `PaginaSistema.kt` |
| Fondos (`fondos-app/`, sencillo) | Buscar en Wallhaven y poner en inicio/bloqueo/ambos | `Fondo.kt` |

Los datos de Axo usan el mismo JSON que `mascota.py` (`datos.json`), pero hoy solo se sincroniza `vida.json` (la casa), no los pendientes.
`Entender.kt` es una traducción línea por línea de `entender()`; `EntenderTest` comprueba que da lo mismo que Python
(`frases.txt` → `esperado.json`, que se regenera con el comando de abajo si cambia `mascota.py`).

## Carpetas, dock derecho y multitarea
- **Ordenar una carpeta:** ábrela, mantén presionado un icono y arrástralo; sácalo de la carpeta y cae en el inicio.
- **Dock derecho:** toca un anillo para ver el detalle; el botón de abajo elige hasta 6 herramientas y su orden. Solo en el inicio.
- **Pestaña de la orilla (en cualquier app):** jálala hacia adentro o tócala y sale «Cambiar a»: tus apps recientes, las parejas
  guardadas y botones de inicio, ventanas, captura y bloquear. El botón de cada fila la pone junto a la app en la que estás y guarda
  la pareja. Arrástrala hacia arriba o abajo para moverla. No sale en el inicio, con el celular bloqueado ni acostado. Se apaga en
  Ajustes → «Dock de la derecha». Necesita el servicio de accesibilidad.
- **Casa de la mascota** (`Casa.kt`, `Vida.kt`, `Eco.kt`; 0.10): igual que en Linux (ver `LEEME.md` §16): cuidados, comida arrastrable, baño, luz, tocarla por
  partes, «Repíteme» (pide el micrófono la primera vez que se usa; no guarda nada), dos juegos, adornos y personalidad.
- **La misma en la laptop** (`Enlace.kt`): Estilo → «La misma en la laptop», con el código que muestra Linux y los dos en la misma wifi. Se junta al volver al
  inicio y poco después de cada cambio; no gasta batería en segundo plano. Si la red no deja encontrarla sola, sale un campo para escribir su IP.
- **La mascota se asoma a chismosear** (`Asomo.kt`): a veces, en vez de colgar, asoma solo la cabeza por la orilla o detrás del dock,
  hasta tres veces seguidas, y vuelve a colgarse. Sobre otras apps sale una vez, por la izquierda o la derecha. Si la tocas se asusta y se esconde.
  Frecuencia en Estilo: Nunca, Poco (15-30 min), Normal (5-12, de fábrica) o Mucho (1-3); «Que se asome ahora» la manda una vez al inicio y otra
  a la siguiente app que abras. Con «Mucho» sale además 8-25 s después de pasar del inicio a otra app. No sale en foco, dormida, bloqueado ni acostado
  (video y juegos); con «No molestar» sí, salvo que se active «Respetar». Debajo del botón dice cuándo salió sobre otra app o por qué no pudo. Sobre otras apps necesita el servicio de accesibilidad.
- **Recientes:** botón abajo a la derecha, o deslizar hacia arriba y sostener. Son tarjetas: a los lados cambias, hacia arriba quitas
  una, el candado la conserva al «Limpiar» (solo limpia la lista: no cierra las apps). Cada una tiene «dividir» (eliges la otra) e
  información; las parejas quedan guardadas arriba y se abren juntas con un toque. «Ventanas abiertas» llama a los de MagicOS.
- **Permisos:** «Acceso de uso» para la lista, y el servicio de accesibilidad «Capa de Lalo: atajos» para dividir, bloquear, capturar
  y abrir los recientes del sistema. No puede leer la pantalla. En Android 13+ primero hay que ir a Información de la app → ⋮ →
  «Permitir ajustes restringidos».
- **Límites:** sin root no se pueden reemplazar los recientes de MagicOS ni cerrar otras apps (para eso, «Ventanas abiertas»). Las tarjetas
  no traen miniatura. Si ya estás en pantalla dividida, «dividir» primero deshace la actual.

## Noticias, Spotify, Fotos, Ola, fondos animados y Seguridad (0.19)
- **Noticias** (`Noticias.kt`): las mismas fuentes; panel, widget 5×3 y herramienta del dock derecho. Caché de 30 minutos.
- **Spotify** (`Spotify.kt`): Música → Spotify, con el mismo Client ID que en Linux: fila, playlists, buscar, me gusta y aleatorio. Conecta con el navegador y vuelve
  por `http://127.0.0.1:8767/callback`; el permiso queda fuera de los respaldos. Sin Premium, tocar una canción la abre en la app de Spotify.
- **Fotos** (`Fotos.kt`): widget 3×3 con las fotos que se elijan (copias reducidas dentro de la Capa). Google Drive no se pasó.
- **Ola** (`Ola.kt`): en la isla y en Música, con lo que suena de verdad. Apagada de fábrica: Android la da solo con el permiso del micrófono (no se graba nada).
- **Fondos animados** (`FondoVivo.kt`): Fondos → Animados: los mismos cuatro shaders de Linux, siguen al dedo. A 30 cuadros (20 en optimizado) y solo cuando se ven.
- **Seguridad** (`Seguridad.kt`): Ajustes → Seguridad. Las herramientas de Kali que Termux trae como paquete propio y sirven sin root, más `sqlmap` (por `pip`): se eligen
  categorías, se copia el comando y se pega en Termux (Android no deja instalar programas dentro de otra app). Usa el mismo `seguridad/catalogo.json` que Linux.
  Termux no trae Metasploit, Hydra, John, Hashcat ni Aircrack-ng. Al actualizar sale una notificación, una sola vez.

## Pendiente (compatible, falta pasarlo)
Música (app con video): en Android no hay `yt-dlp`; falta decidir cómo.

## No compatible (Android no lo permite sin root, o no aplica)
Ecualizador de todo el sistema, terminal (usar Termux), ventanas y botones de ventana, uso real de CPU y procesos
internos de otras apps (SELinux lo niega aunque se dé `DUMP` por adb: probado en el emulador), isla propia encima de otras apps
(fuera del inicio solo queda la notificación en vivo del foco),
actualizador del sistema, volver a una versión anterior de la capa, parches del sistema, PozolPhone (es al revés: controla el celular desde la laptop),
Luna (corre en la ZBook: lo que Axo no entiende se anota como pendiente).
La misma lista está dentro de la app: Ajustes → «Qué hay de Linux en Android» (`COMPATIBILIDAD` en `Paneles.kt`).

## Compilar
```sh
sh android/compilar.sh          # pruebas + APK firmado → dist/lalo-capa.apk
```
Necesita JDK 17+, el SDK de Android (`platforms;android-35`, `build-tools;35.0.0`) en `$ANDROID_HOME` y red a
`maven.google.com`, `repo.maven.apache.org` y `services.gradle.org` (y `dl.google.com` para bajar el SDK).
Regenerar lo esperado por la prueba del intérprete:
`python3 -c "…"` → ver el encabezado de `app/src/test/java/mx/lalo/capa/EntenderTest.kt`.

## Firma
Copia de la llave: repositorio **privado** `lalo-capa-firma` (su `LEEME.md` dice cómo usarla).
Android solo acepta una actualización firmada con la misma llave. `android/firma.properties` (fuera de git) apunta a la
llave (`archivo`, `alias`, `clave`). La llave NO está en el repositorio (es público). Si se pierde, la siguiente versión
obliga a desinstalar la anterior (y se pierden los datos de Axo del celular).

## Probado
En un emulador Android 9 (22 dic 2026): ver `PRUEBAS-NUBE.md` («Capa de Lalo para Android» y «v2») y las capturas en
`pruebas-nube/android/`. Sin probar: el Honor real (tamaño de la isla contra la cámara, foco en la cápsula de MagicOS,
velocidad de núcleos y uso de GPU), música real en la isla, pregunta de inicio de Android 10+, Wallhaven dentro del
emulador, Material You y desenfoque (Android 12+) y dictado.
