# Pruebas en la nube (5 dic 2026)

Se ejecutó **Quickshell de verdad** con end-4 y la colección completa instalada sobre una copia desechable.
Todas las imágenes de `pruebas-nube/capturas/` son capturas reales (`grim`) del programa corriendo.
No hay simulaciones ni maquetas.

## Entorno
| Pieza | Versión |
|---|---|
| Contenedor | Docker `archlinux:latest`, usuario normal `lalo` (no root) |
| end-4 | `21733c3` + submódulo `shapes` (`e31ec4c`) |
| Quickshell | 0.3.2, commit `4f508be` (el que fija end-4), compilado en el contenedor |
| Qt | 6.12.1 |
| Hyprland | 0.57.2 (instalado; **no arranca**, ver abajo) |
| Compositor usado | sway 1.12 sin pantalla: `WLR_BACKENDS=headless WLR_RENDERER=pixman`, 1920x1080 |
| Dibujo | OpenGL por software (Mesa llvmpipe, `LIBGL_ALWAYS_SOFTWARE=1`) |

Paquetes: los de `sdata/dist-arch` que hay en los repos oficiales. Faltaron (solo AUR o bloqueados por la red):
Rubik, Readex Pro, Space Grotesk, adw-gtk-theme, darkly, breeze-plus, wlogout, qt6-avif-image-plugin.
Material Symbols vino del repo oficial (`ttf-material-symbols-variable`). Por eso la fuente de texto es la de respaldo.

## Hyprland: no arranca
```
terminate called after throwing an instance of 'std::runtime_error'
  what():  CBackend::create() failed!
```
La VM (Firecracker) no tiene `/dev/dri` ni módulos del kernel (no hay `vkms`), y sin un dispositivo DRM Aquamarine no tiene backend.
Reintento (6 dic 2026) como usuario `lalo`, anidado en sway: DRM falla (sin seat ni `/dev/dri`) y el backend Wayland
da `Missing protocols` / `Cannot open backend: no allocator available` (sway con pixman no ofrece dmabuf). El kernel de la VM
no tiene DRM (`/sys/class/drm` no existe), así que no hay forma de darle un asignador. Los botones de ventana (hyprbars) siguen sin probar.
`Hyprland --verify-config` sí corre: la configuración Lua **con** los parches da `config ok`.

## Qué se ejecutó y resultado
| Prueba | Resultado | Captura |
|---|---|---|
| end-4 limpio (referencia) | arranca | 00 |
| end-4 + colección, carga sin errores de QML | ✔ tras 2 correcciones | 01 |
| Iconos Ajustes y Ecualizador en la barra | ✔ | 01 |
| Terminal en la barra lateral izquierda (tmux real, `term.py`) | ✔ prompt, pestaña, escritura con acentos y ñ | 02, 15 |
| Barra lateral derecha translúcida | ✔ | 03 |
| Barra de sistema (IPC `barraSistema toggle`), datos reales de la VM | ✔ CPU, RAM, núcleos, discos | 04 |
| Barra de sistema con la esquina inferior izquierda (6 px) y cierre al sacar el mouse | ✔ | 16 |
| Menú multimedia (sustituye MediaControls), por IPC y al pasar sobre la canción | ✔ | 05, 06 |
| Globo líquido de Ajustes (clic) | ✔ | 07 |
| Deslizador "Todo" → escribe `cristal.json` y cambia la transparencia | ✔ | 15 |
| Botón "?" de ventanas y botón Desplazables (escribe el archivo de modo) | ✔ (sin `hyprctl`) | 08 |
| Globo líquido del ecualizador (hover) | ✔ | 09 |
| StyledPopup líquido de end-4 (reloj, recursos) | ✔ | 10, 11 |
| Colores del tema en vivo (matugen verde → morado sin reiniciar) | ✔ en todos los módulos | 12, 13 |
| Agregar al escritorio (ronda 1; **retirado en la ronda 2**) | ✔ los 5 | 15 |
| Arrastrar un widget del escritorio (ronda 1; retirado) | ✔ | 14 |
| Pruebas de lógica (`*/prueba.py`) contra el clon limpio | ✔ las 5 | — |
| Parches: aplicar y quitar en memoria, los 17 | ✔ quedan idénticos al original | — |

## Errores encontrados y corregidos
Rama `ccr-4f1a2c49-6hpu5l`. Sin cambios de diseño.

1. **`Cannot override FINAL property`** (Qt 6.12: `icon` de los botones es FINAL). Impedía cargar **toda** la barra.
   - `ecualizador/qml/EqPanel.qml` (`HeaderButton`, `MediaButton`) y `multimedia/qml/MediaView.qml` (`MediaKey`):
     `property string icon` → `property string simbolo`.
2. **Mismo error** en `comun/LiquidDrop.qml`: `property real top` → `cima`. Impedía cargar la barra (vía SysTrayMenu).
3. **Puntos sueltos fuera del panel Ajustes** (captura 07, antes): end-4 pone el punto final del deslizador en 1 y
   `to` es `Cristal.maximo` (0.9). En `ajustes/qml/AjustesPanel.qml` se agregó `stopIndicatorValues: [Cristal.maximo]`.

Avisos que también salen en end-4 limpio, no son de la colección: `NotificationPopup.qml TypeError 'enable'`,
`BarContent.qml Unable to assign [undefined] to double`, `ToolbarTabBar.qml`, `Anime.qml commandPrefix`, y los de Hyprland/cliphist/pipewire.

## Observaciones (no corregidas, decidir)
- **Posiciones por defecto de los widgets de escritorio se enciman**: Ajustes (60,560) se ajusta al borde y queda encima
  del Ecualizador (60,100); el Ecualizador queda encima del reloj de end-4. Se pueden arrastrar (probado).
- Ecualizador de la barra: se abre al pasar el mouse y el clic **alterna**; si se pasa y luego se hace clic, se cierra.
- Barra de sistema: deja un hueco grande entre "CPU y temperaturas" y "Discos" (la VM no tiene sensores; en el
  widget de escritorio no pasa).
- Al iniciar por primera vez, `MaterialThemeLoader` de end-4 no vigila `colors.json` si aún no existe (cosa de end-4).

## Sin probar
- **Todo lo que depende de Hyprland**: modo de ventanas (`lalo-ventanas.lua`, `colresize`/`move`/`swapcol`, gestos,
  Super+Ctrl+Alt+V, `hyprctl reload`), reglas de desenfoque (`rules.lua`), ocultar widgets con pantalla completa.
- Desenfoque real: sway no desenfoca; la transparencia se ve sobre fondo negro, sin fondo de pantalla.
- Ecualizador de audio real: no hay PipeWire (`eq.py write`, `lalo-eq.service`, compresor SC4, filter.smart).
- Reproductor MPRIS real, letras de lrclib.net, cava.
- Extraer discos USB/SD (la VM solo tiene discos internos).
- Menú de clic derecho de la bandeja (`SysTrayMenu`, no había apps en la bandeja).
- Fuentes Rubik/Readex/Space Grotesk (bloqueadas) y GPU real (Quadro T1000).
- `instalar.py` (aún no existe).

## Cómo repetirlo
`pruebas-nube/herramientas/`: `montar.py` (copia end-4 + colección + parches en un HOME desechable),
`correr.sh` (arranca `qs -c ii` y captura), `q.sh` (IPC, capturas), `ciclo.sh` (montar + correr + errores) y
`vp.c` (puntero virtual `wlr-virtual-pointer` para clics, hover y arrastre en sway sin pantalla).
Pasos: contenedor Arch con `--network host`; `pacman` con los paquetes de `sdata`; compilar Quickshell `4f508be`;
`git submodule update --init` en end-4; `setcap -r /usr/bin/sway` (Docker no permite `cap_sys_nice`);
sway sin pantalla; `qs` con `LIBGL_ALWAYS_SOFTWARE=1` (con `QT_QUICK_BACKEND=software` la terminal sale vacía porque
el `OpacityMask` del SwipeView no se dibuja).

---

# Ronda 2 (5 dic 2026, rama `lalo/sin-escritorio-eq`)

## Cambios
1. **Sin widgets propios en el escritorio**: `parches.familia()` ya no importa ni carga ecualizador/terminal/ajustes;
   solo `BarraSistema` y el menú multimedia. Quitados los botones "agregar al escritorio" de EqPanel, MediaView,
   AjustesPanel, SistemaPanel y TerminalPanel. Los `*DesktopWidget.qml` se conservan pero no se copian
   (`montar.py` los salta). Los widgets de end-4 (reloj) siguen igual. CLAUDE.md y LEEME.md actualizados.
2. **Icono del ecualizador** a la izquierda de los indicadores de CPU/memoria (`BarEq` antes de `Resources`).
   Ajustes sigue junto a la bandeja. Captura: `ronda2/eq-junto-a-recursos.png` (globo líquido pegado a la barra,
   lejos de la esquina de la barra izquierda).
3. Errores: ninguno nuevo que impidiera usar los widgets. (Durante la edición se me fue una `}` en Ajustes y
   Sistema; detectado al correrlo y corregido.) Las 5 pruebas de lógica pasan.

## Video `ronda2/widgets-demo.mp4` (95 s, con sonido)
Grabación real de la pantalla de sway (`wf-recorder`) y del audio que sale del ecualizador (`pw-record` del
sumidero), unidos con ffmpeg. Muestra:
- 4 fondos (ScarletTree, Coast, MilkyWay, Kokkini; de `plasma-workspace-wallpapers`) puestos con
  `switchwall.sh --image` de end-4: cambian los colores del tema en vivo en barra, menús y paneles.
- Pista sintetizada por mí (`herramientas/pista.py`, sin material de terceros) en mpv + mpv-mpris.
- Menú multimedia con espectro (cava sobre el audio ya ecualizado).
- Ecualizador: presets Bass, Treble, Rock, Flat; compresor encendido con Noche y Punch, y apagado. El filtro de
  PipeWire (`lalo-eq.conf`, filter.smart, SC4) procesa el audio de verdad: se oye el cambio.
- Ajustes: deslizador "Todo" a tres valores (transparencia en vivo).
- Barras laterales derecha e izquierda (terminal) y barra de sistema por la esquina inferior izquierda.

## Piezas del entorno de prueba (no son de la colección)
- Sin systemd: `herramientas/systemctl` imita solo `--user enable/start/stop lalo-eq`.
- Sin tarjeta de sonido: sumidero nulo "salida" (`herramientas/audio.sh`).
- venv de end-4: su `requirements.txt` no se puede resolver (cryptography vs cffi); se instaló solo
  materialyoucolor 2.0.10, pillow y numpy. Faltan `kde-material-you-colors` (avisos inofensivos de jq/hyprctl).

## No se pudo mostrar ni probar
- **Letras**: lrclib.net bloqueado por la red, y la pista es propia (no tiene letras).
- **Desenfoque**: sway no desenfoca.
- **Ventanas desplazables**, atajos, gestos y todo lo de Hyprland (no arranca sin GPU).
- **Batería**: la VM no tiene. **Extraer discos**: solo discos internos.
- Menú de la bandeja; tema claro/oscuro manual (necesita Hyprland); fuentes Rubik/Readex/Space Grotesk.
- Sonido por hardware real (solo sumidero nulo) y GPU real.
- Instalador: pendiente del visto bueno.

---

# Ronda 3 (5 dic 2026, misma rama `lalo/sin-escritorio-eq`)

## Cambios
- **Barra de sistema, CPU**: modelo, hilos y frecuencia máxima; anillo de temperatura de la CPU (paquete) junto a CPU y RAM;
  carga media 1/5/15 min, carga por hilo, procesos e hilos totales, tiempo encendido; uso y GHz de cada hilo.
- **Barra de sistema, apps**: además de Recientes y Más usadas (ya existían; en la ronda 2 salían vacías porque no había
  ventanas), nueva lista "Más CPU ahora" (5 apps agrupadas por nombre: % de CPU, hilos, RAM).
- **Analizador RTA** en el panel del ecualizador (`rta.py` + `RtaState/RtaView/RtaCard/RtaVentana.qml`): tercios de octava
  20 Hz–20 kHz en dBFS con picos retenidos, del audio que sale (después del EQ). Botones: mostrar/ocultar, ventana flotante,
  siempre al frente. `parches.familia` carga `RtaVentana`; `parches.reglas` añade la regla flotante de Hyprland.

## Probado aquí (capturas reales en `ronda3/`)
| Prueba | Resultado | Captura |
|---|---|---|
| QML carga sin errores nuevos | ✔ | — |
| RTA en el panel con audio real (mpv → EQ → salida) | ✔ | 01 |
| Ocultar/mostrar; `rta.py` se detiene al ocultar y al cerrar el panel | ✔ (0 procesos) | — |
| Ventana flotante (`FloatingWindow`) | ✔ en sway (con regla flotante de prueba) | 02 |
| Siempre al frente sobre una terminal en pantalla completa; arrastre por la cabecera; posición guardada | ✔ | 03 |
| Calibración: seno a escala completa = 0 dBFS en su banda | ✔ (numpy) | — |
| Barra de sistema con los datos nuevos (VM: 4 hilos, sin sensores) | ✔ | 04 |
| `Hyprland --verify-config` con las reglas nuevas | ✔ `config ok` (sí detecta campos inválidos) | — |
| Pruebas de lógica `*/prueba.py` | ✔ las 4 que no necesitan texlua | — |

## Corregido durante la prueba
- `pw-record` a stdout escribe un encabezado AU (big-endian) → NaN. Ahora usa `--raw`; además se filtran NaN.
- Arrastre del modo siempre al frente se pasaba de largo (la capa se movía con retraso). Ahora es una capa transparente a
  pantalla completa con máscara de entrada solo en la tarjeta: arrastre exacto.
- Procesos sin icono mostraban un cuadro roto: ahora un símbolo genérico.

## Sin probar
- En Hyprland: la regla flotante de la ventana (en sway se usó `for_window ... floating enable` solo para la prueba),
  el desenfoque de la capa `lalo-rta`, el cambio de tamaño de la ventana flotante con el compositor.
- Al pasar de ventana flotante a siempre al frente, la tarjeta aparece en su última posición guardada, no donde estaba la
  ventana (Wayland no da la posición de una ventana normal).
- Temperatura de CPU y GHz por hilo: la VM no tiene sensores ni cpufreq (en la ZBook sí: coretemp).
- `numpy`: se usa el del venv de end-4; si falta, el RTA muestra "Falta numpy".

---

# Ronda 4: instalador (5 dic 2026, rama `lalo/sin-escritorio-eq`)

`dist/lalo-widgets-instalador.sh` (un solo archivo, 85 KB). En la laptop, desde fish: `sh ~/Descargas/lalo-widgets-instalador.sh`.

## Probado aquí (contenedor Arch, sway sin pantalla, usuario normal)
Base: end-4 `21733c3` limpio + una pestaña "Monitor de temperatura" simulada en `SidebarLeftContent.qml` (`herramientas/limpio.sh`).
| Prueba | Resultado | Captura |
|---|---|---|
| Abrir el archivo descargado sin terminal (como doble clic): copia el instalador, crea el lanzador y abre kitty | ✔ | 01 |
| Simular instalar todo: muestra diferencias y comandos sudo; no escribe nada | ✔ | — |
| Instalar todo tecleando en la terminal (wtype): comprobación, respaldo, "s" a modificar, servicio del EQ | ✔ | 02 |
| Quickshell recarga solo, sin errores nuevos; no se cerró nada | ✔ | 04 |
| Barra izquierda: pestañas Terminal y Monitor de temperatura funcionan | ✔ | 03 |
| Quitar solo la terminal: vuelve la pestaña de IA, el monitor se conserva, se borran sus archivos | ✔ | — |
| Quitar todo: los 17 archivos de end-4/Hyprland quedan idénticos al original (con el monitor) | ✔ | — |
| Volver a abrir el archivo descargado: pregunta antes de reemplazar el instalador (guarda el anterior) | ✔ | — |
| `prueba_instalador.py`: 64 combinaciones de módulos aplican, quitar es exacto, cambiar de combinación también | ✔ | — |

## Corregido durante la prueba
- Al quitar un módulo quedaba su carpeta vacía; ahora se borra.
- `__pycache__` junto al instalador hacía creer que había cambiado; ya no se genera y se ignora al comparar.
- `tmux.conf` de la terminal se agregó a los archivos que se ofrecen borrar al quitarla.
- Error de MI simulación (no del instalador): el monitor estaba en distinto orden en pestañas y contenidos.

## Sin probar
- En CachyOS real: Hyprland (configerrors y recarga), `systemctl --user` real (aquí hay un sustituto), `pacman` y `sudo`
  (aquí se respondió "No" a los comandos sudo), el lanzador desde el menú de apps de Hyprland/end-4, la pestaña real del
  monitor de Lalo (solo una simulación con las mismas líneas).
- Al quitar el ecualizador, mpv se pausó (desapareció su salida de audio); hubo que darle play.

---

# Ronda 5: fotos y ola (5 dic 2026, rama `lalo/sin-escritorio-eq`)

Instalado con `herramientas/montar.py` (todos los módulos) sobre end-4 `21733c3`; mpv sonando por la salida nula.
| Prueba | Resultado | Captura |
|---|---|---|
| Quickshell carga fotos y ola sin errores QML | ✔ | — |
| Ola pegada a la barra, color de la barra (tema), se mueve con el audio (cava) | ✔ | 01, video |
| Widget de fotos en el escritorio, cambia al azar, controles al pasar el mouse | ✔ | 01, 04 |
| Gestor: Galería (filtros por fuente, 19 fotos locales) y Fuentes (carpetas, Drive, Google Fotos) | ✔ | 02, 03 |
| Ajustes: secciones "Fotos" y "Ola de la barra"; cambiar a blanco y altura 115 se aplica y se guarda | ✔ | 05, 06 |
| `fotos/prueba.py`: listado local, inicio de sesión PKCE, selector, descargas y token 600 (Google simulado) | ✔ | — |
| `prueba_instalador.py`: 256 combinaciones x 17 archivos | ✔ | — |

Video real con audio: `ronda5/ola-con-audio.mp4` (10 s).

## Corregido durante la prueba
- El panel de Ajustes se salía de la pantalla al abrir una sección: ahora se desplaza y solo abre una sección a la vez.
- Mi error en el contenedor: al preparar fotos borré los fondos de prueba de ~/Imágenes; repuse Coast.png.

## Sin probar
- Google Drive (rclone) y Google Fotos (selector) reales: la red de la VM bloquea Google y no hay credenciales.
- Selector de carpetas del sistema (kdialog/zenity).

## Instalador con fotos y ola (6 dic 2026)
`dist/lalo-widgets-instalador.sh` regenerado. Prueba real: end-4 limpio + monitor simulado, abrir el archivo descargado,
instalar "t" (8 módulos) en kitty: copia fotos, ola y la base DesktopWidget.qml, modifica 17 archivos con respaldo,
Quickshell carga sin errores QML; ola y widget de fotos visibles (capturas 07 y 08). Comandos sudo respondidos con "No".
- Hyprland: desenfoque de la ola y del widget, y que la ola no tape clics (aquí sway; su máscara es vacía).

---

# Ronda 6: administrador de tareas y barra de sistema (6 dic 2026)

Instalado "Tareas" con el instalador (agregó y actualizó Sistema) sobre la instalación anterior con el monitor simulado.
| Prueba | Resultado | Captura |
|---|---|---|
| Barra de sistema como antes, sin las barras por hilo; apps en una hilera (2 + 2) | ✔ | 01 |
| Pestaña "Tareas" junto a Terminal y Monitor; con 4 pestañas se compactan y todo queda clicable | ✔ | 02 |
| Procesos: buscar "sleep", seleccionar y "Finalizar tarea" (el proceso terminó) | ✔ | 03, 04 |
| Rendimiento: batería, medidores, carga, uso por hilo y discos | ✔ | 05 |
| Inicio: apagar una línea de hypr/custom/execs.lua (queda «-- lalo-off ») y protegido lo de end-4 | ✔ | 06 |
| `tareas/prueba.py` (Hyprland, autostart, servicios, procesos) y `prueba_instalador.py` (512 combinaciones) | ✔ | — |

## Corregido durante la prueba
- La primera reducción de la barra de sistema quitó demasiado; Lalo pidió volver a lo de antes y quitar solo los hilos.
- La fila de hilos nunca ocupaba el ancho: el título de la sección y cada columna limitaban el ancho máximo.
- Con 4 pestañas el contenido de la barra izquierda se salía de su fondo y ahí no llegaban los clics (interruptores).
- El autostart del usuario no tenía prioridad sobre el del sistema, y un servicio apagado desaparecía de la lista.
- Docker se detuvo dos veces en la VM; se agregó `herramientas/arrancar.sh` para levantar la sesión de prueba.

## Sin probar
- Servicios de usuario reales (aquí `systemctl --user` es un sustituto), autostart en una sesión real de Hyprland
  (Hyprland no lo ejecuta solo; depende de cómo arranque la sesión en CachyOS), "Ubicación" (abre el gestor de archivos)
  y prioridad baja desde la interfaz (sí en la prueba del motor).

---

# Ronda 7: ecualizador (6 dic 2026)

Filtro real (`pipewire -c lalo-eq.conf`, como el servicio) con mpv sonando. Medición con tonos puros enviados al filtro
y grabados del monitor de la tarjeta enlazado a mano (`herramientas/medir_eq.py`).
| Prueba | Resultado | Captura |
|---|---|---|
| Cada banda a +12 dB, cambiada en vivo con `eq.py set` (pw-cli): pico en 31, 63, 125… 16k exactos | ✔ | — |
| Preset Bass: curva medida = calculada en 21 frecuencias (< 0.05 dB; 31 Hz: 0.2 dB, error de medición) | ✔ | — |
| RTA con tonos de 20 Hz a 16 kHz: cada uno en su tercio de octava, nivel ya ecualizado | ✔ (tras corregir) | — |
| Panel: clic en Bass, el filtro cambia y el RTA muestra los graves arriba | ✔ | 01 |
| `ecualizador/prueba.py` | ✔ | — |

## Corregido
- RTA leía el audio antes del ecualizador (desvío de filter.smart de WirePlumber); ahora enlaza a mano el monitor.
- RTA en graves: resolución insuficiente (un tono encendía tres bandas); ahora FFT larga por debajo de 250 Hz.

## Sin probar
- Tarjeta de sonido real, `systemctl --user` real (aquí el filtro se lanzó a mano), compresor con audio real,
  cambio de salida (audífonos/HDMI) con el RTA abierto en una sesión real.

---

# Ronda 8: rendimiento en la barra de sistema (6 dic 2026)

| Prueba | Resultado | Captura |
|---|---|---|
| Esquina inferior izquierda: el panel muestra batería, CPU con uso por hilo y discos (vista de Rendimiento) | ✔ | 01 |
| Tareas solo con Procesos e Inicio | ✔ | 02 |
| Registro de Quickshell sin errores de sistema/ ni tareas/ | ✔ | — |

Sin probar: batería y temperaturas reales (la VM no tiene), en la laptop.

---

# Ronda 9: selector de fondos, versión sencilla (6 dic 2026)

Instalado "Fondos" con el instalador del repo (módulo 10) sobre los otros 9. Red: se permitió wallhaven.cc,
th.wallhaven.cc y w.wallhaven.cc en el entorno de la nube.
| Prueba | Resultado | Captura |
|---|---|---|
| Abrir con `qs -c ii ipc call fondos toggle`: 24 más populares con miniaturas reales | ✔ | 01 |
| Elegir uno: vista previa, resolución, peso y colores | ✔ | 02 |
| Aplicar: descarga el original (16.7 MB) a ~/Imágenes/Wallpapers y end-4 cambia fondo y colores | ✔ | 03 |
| `prueba_instalador.py` (1024 combinaciones) | ✔ | — |

Al terminar se volvió a poner el fondo anterior (Coast.png). En sway la ventana sale en mosaico; en Hyprland la regla
la deja flotante (sin probar). Sin probar: búsqueda con texto y "Mis fondos" desde la interfaz, página siguiente al
desplazarse, la laptop.

---

# Ronda 10: Fondos como app independiente (6 dic 2026)

| Prueba | Resultado | Captura |
|---|---|---|
| `dist/lalo-fondos-instalador.sh` opción 1: instala, crea el lanzador, abre la app | ✔ | 01 |
| Elegir y aplicar: switchwall.sh cambia el fondo; la app toma los colores nuevos en vivo | ✔ | 02 |
| Comando del lanzador con la app abierta (no abre otra) | ✔ (rc 0, una instancia) | — |
| Opción 2: quita con respaldo, los fondos descargados se quedan | ✔ | — |

Al terminar se quitó la app del contenedor y se volvió a poner Coast.png. Sin probar en la laptop ni en Hyprland.

---

# Ronda 11: fondos animados e interactivos (6 dic 2026)

Red: se permitieron commons.wikimedia.org, upload.wikimedia.org, moewalls.com y motionbgs.com.
| Prueba | Resultado | Captura |
|---|---|---|
| MotionBGs: 60 recientes y búsqueda (rain: 36) con miniaturas | ✔ | 01 |
| Aplicar un video: descarga 1080p (12 MB), se reproduce detrás de las ventanas y end-4 toma sus colores | ✔ | 02 |
| Cerrar la ventana: el video sigue; reabrir con el lanzador | ✔ (tras corregir) | — |
| Shaders Aurora, Fluido, Estrellas y Ondas como fondo, con el ratón encima | ✔ | 03 |
| Wikimedia Commons: búsqueda desde fondos.py (ocean: 26) | ✔ | — |
| Instalador: instala, añade las líneas a hypr/custom, quita y deja execs.lua idéntico al original | ✔ | — |

## Corregido
- Reabrir la ventana tras cerrarla no funcionaba (ahora se recrea con LazyLoader y la señal closed).
- El ratón de los shaders estaba invertido en vertical; fondo de los shaders gris en tema claro.
- Un shader sin nombre se cargaba al arrancar antes de leer el estado.

## Sin probar
- La vista previa en video de resultados de internet (en la nube FFmpeg no pasa por el proxy; se ve la miniatura).
- Wikimedia desde la interfaz, Hyprland (arranque con hl.on("hyprland.start"), regla flotante), rendimiento y batería
  con la Quadro, varias pantallas, la laptop.

## Ronda 12: la app de fondos dejaba la pantalla negra al cambiar de video
- En la laptop la app no aplicaba el fondo la primera vez: si no existía `fondo-animado.json`, la app no terminaba
  de cargarlo y nunca creaba la capa del fondo. Corregido. También el error `replace of undefined` en "Mis fondos".
- Segundo cambio de video = pantalla negra: se cambiaba `source` de un `Video` que ya corría. Ahora se crea un
  reproductor nuevo por cada video. Probado en la nube con IPC (`qs -c lalo-fondos ipc call fondos video RUTA`):
  banca → Tokio → banca → Tokio sin negro (`pruebas-nube/ronda12/`). Sin probar en Hyprland.
- Pausa cuando no se ve: `fondos.py vigilar` mide qué fracción de cada pantalla tapan las ventanas visibles
  (Hyprland: socket de eventos + `hyprctl -j clients/monitors`; sway: `swaymsg`). Más de la mitad tapada:
  el video se pausa y el shader deja de animarse. Medido en la nube (decodificación por software):
  ventana encima 0 % CPU; escritorio libre ~159 %; ventana encima otra vez 0 %. La parte de Hyprland, sin probar.
- Lanzador: ahora `abrir.sh` (abre por IPC; si la app no responde en 3 s la mata y la reinicia). Probado: app
  corriendo, app detenida con `kill -STOP` (colgada) y app cerrada: en los tres casos se abre la ventana.
  La app ya no se cierra sola (salir dejaba a veces la instancia colgada y bloqueaba abrirla). El instalador
  ofrece quitar el ícono viejo `lalo-fondos.desktop` (módulo 10) y reiniciar la app si estaba corriendo.
- Confirmado por Lalo en la laptop (Hyprland): `vigilar` da `{"eDP-1": 0.96}` con una ventana encima y la app
  de fondos queda en 0.0 % de CPU (pausada). end-4 (`qs -c ii`) usa por su cuenta ~20-28 %.
- Consumo de end-4 en la laptop con música: hilo principal ~10 % + dibujo ~5 %, por la ola (cava a 60 cuadros/s).
  Cambio: cava a 30 cuadros/s (la suavidad se ajusta para que se sienta igual) y no se redibuja si los niveles
  no cambian. En la nube, con música: end-4 de 18.6 % a 10.7 % de CPU. La ola se sigue viendo (`ronda12/05`).
- Ola, segunda parte: congelando cava el hilo principal de end-4 baja a 0 %; sin redibujar la ola (solo leyendo
  cava) queda en 0.7 %, o sea que el costo era rehacer el camino SVG del Shape en cada cuadro. Ahora la ola es un
  ShaderEffect (`ola/qml/ola.frag`, compilado a `.qsb`; misma curva Bézier). Hilo principal con música:
  ~4-5 % → ~1.7 %. Se mueve (`ronda12/06`, tres capturas seguidas).
- Ecualizador: quitado el preamp (bajaba todas las bandas lo que subía el pico de la curva). Con b5 en +8 dB en
  PipeWire: `pre_l:Mult` 1.0, `b5_l:Gain` 8, el resto 0. Puede recortar con subidas grandes; el compresor lo evita.
- App de fondos: la rejilla volvía al inicio cada vez que cargaba más resultados (se reemplaza el arreglo del
  modelo); ahora recupera la posición. Probado arrastrando hasta cargar 321 resultados: sigue abajo (`ronda12/07`).
  Vista previa: igual que el fondo, cambiar `source` de un Video que ya corre no cargaba el segundo; ahora un
  reproductor por elemento y aviso si falla. Dos previas seguidas de MotionBGs cargan y se mueven.

## Rama ligera (6 dic 2026): end-4 real en el contenedor (sway sin pantalla, Quickshell 0.3.2, Qt 6.12)
Ejecutado: pestaña Noticias con un RSS de prueba (los medios reales están bloqueados por la red de la nube), menú
Windows 11 con Super (IPC `search`), tema rosa con un fondo de cerezos (`rosa.py` → `#d790b3`), desenfoque
prerenderizado en ambas barras laterales, el menú y el reproductor (con música sonando en mpv), Papirus-Light
(forzado con `QS_ICON_THEME`; en la laptop lo toma de kdeglobals). Video: `pruebas-nube/ligera/03-*.mp4`.
Corregido:
- La barra izquierda reemplaza los hijos de su fondo (`children = [...]`) y el vidrio quedaba sin padre: ahora va como
  hermano detrás del fondo.
- El reproductor sin el desenfoque de Hyprland era ilegible: la gota líquida se rellena con la imagen desenfocada
  (`ShapePath.fillItem` + `fillTransform`, Qt ≥ 6.8).
- Prueba del instalador: los módulos sin parches (iconos, chrome) ya no multiplican las combinaciones.
Sin probar: hyprbars, minimizar/restaurar, la regla `blur = false` en Hyprland, papirus-folders (no se pudo bajar el
script aquí), Chrome/VA-API, la barra abajo o vertical con el vidrio, el cuadro de pausa de la app de fondos.

## Modos, Super+Z, colores y desenfoque ajustable (6 dic 2026, end-4 real en el contenedor)
- Ajustes: el deslizador de desenfoque rehízo la imagen (nivel 1 → `desenfoque-*.jpg` nuevo; la barra izquierda se ve más
  borrosa). Muestra durazno → `accentColor` `#f3b6a0`, colores y deslizadores (tono/intensidad) cambiaron solos; «Fondo»
  volvió al rosa del fondo (`#884b6b`).
- Instalador empaquetado sobre end-4 LIMPIO: opción 6 (solo menú) → botón de apps en la barra, IPC `menuApps`, clic abre
  el menú, `SUPER + Z` en keybinds.lua. Modo normal + recomendados → Terminal, ecualizador en la barra, sin vidrio;
  opción 7 → optimizado: solo cambia rules.lua (`blur = false`), aparece el vidrio; + Noticias junto a Terminal.
  Captura: `pruebas-nube/ligera/04-modo-normal-vs-optimizado.png`.
- Corregido: `_swap` podía tomar una línea ya desactivada (`// lalo-off`) al retroceder la sangría; dos respaldos en el
  mismo segundo compartían carpeta; a Ajustes le faltaba `QtQuick.Controls`.
- Prueba: 16 491 combinaciones en los dos modos; cambiar de modo solo cambia `hypr/custom/rules.lua`.
- Sin probar: Super+Z en Hyprland real, desenfoque en vivo del modo normal (no hay Hyprland aquí), servicio del ecualizador.

## Instalador por secciones (6 dic 2026)
Sobre end-4 limpio en el contenedor: primera instalación (optimizado, paquetes básicos: muestra los comandos y no los
ejecuta si se responde No, recomendados instalados). Actualización: detectó un archivo modificado del menú
(«1 archivo(s) por actualizar») y lo repuso con respaldo. Sin probar: instalar los paquetes básicos de verdad (pacman/paru
en la laptop), la suite Craft en Hyprland.
- Opción «fondo pixel art morado rosa»: con otro fondo puesto (Coast), descargó y verificó el 4K y lo aplicó; primario
  `#884b6b` como en las pruebas. Corregido: si `xdg-user-dir` no tiene carpetas configuradas usa `~/Imágenes`.

## Actualizador (6 dic 2026, rama `lalo/ligera`)
Probado en el contenedor Arch:
- Revisión real con pacman: base de datos aparte (hubo que dar la carpeta `sync` al usuario `alpm` de pacman 7), 45 paquetes
  pendientes, 6 de Hyprland quedan fijos, sin errores en la prueba en seco.
- Reglas: una noticia con «requires manual intervention» frena la actualización (feed local de prueba: la red bloquea archlinux.org).
  Sin acceso a las noticias, no actualiza (`no pude leer las noticias de Arch`).
- IA: el pedido a Ollama y la lectura del veredicto, con un servidor de imitación (la red bloquea `registry.ollama.ai`: **el modelo
  real no se probó**).
- Actualización real (`ahora`) en una copia desechable del contenedor: 45 paquetes actualizados, Hyprland quedó en 0.57.2, sus
  bibliotecas y las de Quickshell sin faltantes; la revisión siguiente da 0 pendientes. La copia se borró.
- Interfaz en end-4: icono, punto de aviso, panel líquido (listo / necesita revisión), botón desactivado si hay conflicto, notificación.
  Capturas `pruebas-nube/ligera/06..08`. Corregido: el panel no tenía ancho propio (el texto se salía de la gota); el estado no se
  leía si el archivo aparecía después de arrancar end-4.
- `systemd-analyze verify` de las unidades: sin errores. `prueba_instalador.py`: 32 890 combinaciones OK.

IA real (después de permitir archlinux.org y registry.ollama.ai), en una copia desechable con `ollama` 0.40 y `qwen2.5:1.5b`
(descarga ~10 s): con la primera versión (un solo juicio sobre noticias + paquetes) **se equivocaba**: marcaba conflicto sin
noticias y copiaba el texto del ejemplo. Rediseño: la IA solo responde, por cada noticia, si pide pasos a mano (salida con esquema
JSON); las noticias de paquetes no instalados y los avisos de seguridad («Update to X ≥ v to prevent…») se descartan sin IA.
Con las 11 noticias reales del feed: descarta 9 y frena por 2 (incidente de paquetes maliciosos del AUR, iptables → nft), ~4 s
por noticia aquí. Con ejemplos en el texto de la pregunta el modelo marcaba todo: se quitaron. Captura `09-actualizador-ia-real.png`.

Sin probar: `instalar-sistema.sh` (sin systemd en el contenedor), el temporizador, polkit y los botones lanzando el servicio, snapper,
el modelo `qwen2.5:1.5b` en la ASUS (tiempo y memoria).

## Instalador maestro y Luna (6-7 dic 2026, rama `lalo/ligera`)
Instalador maestro (CachyOS nuevo con KDE → end-4 → colección):
- Contenedor Arch limpio (sin end-4), usuario normal, respuestas tecleadas por una pty: el menú detecta que falta end-4,
  lo descarga en `21733c3` (con su submódulo) y abre `./setup install`; end-4 detecta Arch, pide sudo y empieza las
  dependencias.
- **Detenido por la red de la nube:** los paquetes del AUR de end-4 bajan archivos de GitHub (archive/raw, que redirigen a otros
  servidores) y de `events.ccc.de`; el proxy responde 403 (18 paquetes). No llegó a instalar Hyprland ni Quickshell. En la laptop
  esos servidores no están bloqueados. El contenedor se borró.
- Corregido: sin entrada (terminal cerrada) el instalador repetía «Elige 1 o 2» para siempre; ahora sale. Si se abre como root
  avisa (end-4 se niega).
- El paquete no lleva ningún archivo de Luna. `prueba_instalador.py`: 65 674 combinaciones OK.
- Sin probar: la instalación completa de end-4, KDE y SDDM, Hyprland después de instalar.

Luna en end-4 (contenedor `arch`):
- Panel: escribir, enviar, tarjeta de permiso, «Permitir» → «Ejecutando» → resultado; dos acciones seguidas en la misma
  conversación (crear `/tmp/luna-prueba.txt` y agregarle una línea): el archivo quedó con «hola» y «mundo».
  Capturas `pruebas-nube/luna/01-permiso.png` y `02-segunda-accion.png`.
- Corregido: qwen2.5:7b decía «He añadido la línea» sin llamar a la herramienta (el historial solo guardaba textos). Comparación
  con historial limpio, 3 intentos por pedido: qwen2.5:7b usó la herramienta en 9 de 15 casos, qwen3:8b en 15 de 15 (y no la usó
  para «¿Qué hora es?»). Modelo por defecto: `qwen3:8b`.
- Corregido: el recuadro del resultado anterior seguía visible con una petición nueva.
- Entrenamiento de voz (`PRUEBA=1`, CPU, 24 frases, 1 época): completo hasta exportar `luna-prueba.onnx`, que genera audio.
  Corregido: el guardado por `val_mos` detenía el entrenamiento (UTMOS no se pudo bajar desde la nube).
- Nota de la prueba: `wtype` pierde la primera letra y un clic sin mover antes el puntero no lo toma el botón; con teclado y
  ratón reales no pasa (en la tercera petición se escribió un espacio inicial).
- Sin probar: GPU, el entrenamiento real (horas), `pkexec`, la búsqueda web desde la nube, el servicio de systemd,
  la velocidad de qwen3:8b en la Quadro T1000 (4 GB: parte del modelo va en la CPU).

Luna, segunda ronda (7 dic 2026, qwen3:8b, contenedor `arch`):
- Bienvenida del primer inicio del día: el panel se abre solo, habla y se cierra; grabada y transcrita: «Buenas noches, Lalo.
  Hoy es lunes 7 de diciembre de 2026, son las 1.37». Corregido: de madrugada decía «Buenos días»; el saludo no se guardaba
  en la conversación (si el panel aún no se conectaba, no aparecía) y el panel no se abría.
- Voz completa: «Oye Luna» → orden → Luna pide permiso en voz alta («…¿Me das permiso?») → «Sí, adelante» → ejecuta y
  confirma. Whisper entendió mal una ruta dictada con la voz sintética (`luna-voz` → `tmp-luna-bos`): dictar rutas es poco fiable.
  En la CPU del contenedor qwen3:8b tardó 3.5 min en decidir; en la ZBook falta medirlo.
- Micrófono apagado (`pactl set-source-mute`): no despierta con «Oye Luna»; al encenderlo vuelve a oír. «Oye Luna» sin
  pregunta → «¿Sí? Dime.» y espera.
- Búsqueda web: desde la IP de la nube DuckDuckGo responde con su página de verificación de robots («anomaly») y Wikipedia
  con 429; no se intentó esquivar la verificación. Sin probar desde la casa de Lalo.

Luna, tercera ronda (7 dic 2026): buscador local e instalador de prueba
- SearXNG (`buscador.sh`, 17 s; repetirlo no rehace nada) arrancado con la línea exacta de `lalo-searxng.service`:
  «¿Qué clima hace hoy en Monterrey?» → Luna buscó y respondió con datos de los resultados (22-23 °C, nubes y claros).
  `systemd-analyze verify --user` no corre aquí (sin gestor de usuario).
- Corregido: Luna mandaba sus llamadas a Ollama por el proxy si había `http_proxy` (405); ahora lo local va directo.
  Un panel que se desconectaba de golpe dejaba un error largo en el registro.
- Instalador de prueba (`dist/lalo-luna-prueba.sh`) sobre una copia limpia de end-4 con la colección en modo normal (instalada
  con el grande): instaló solo Luna (icono en la barra, Super+Alt+L, servicios, archivos), con respaldo. Después, el grande hizo
  «actualizar instalados» y conservó Luna sin marcar nada para borrar.
- **Corregido en el instalador grande:** `_disponible()` daba siempre «sí» (un generador de `glob` cuenta como verdadero aunque
  esté vacío): no ocultaba Luna; en modo normal la recomendaba y fallaba al copiar `luna.py`. En modo optimizado (ASUS) no
  estaba entre los recomendados, pero salía en la lista.
- Sin probar: `preparar.sh` completo en la ZBook (modelos, servicios de systemd), SearXNG desde la red de la casa.

## Fondos animados: «al reiniciar se quedan estáticos» (7 dic 2026, rama `lalo/ligera`)
- Causa reproducida en el contenedor (end-4 real + app `lalo-fondos`, sway sin pantalla): el fondo de end-4 y el animado
  comparten la capa Bottom; si el de end-4 se crea después (inicio de sesión, reinicio de end-4, pantalla reconectada),
  lo tapa. La app seguía corriendo y el video reproduciéndose debajo.
- Corrección: `shell.qml` remonta la capa tras cambios de pantallas, 4 s después del arranque oculto y cuando
  `fondos.py vigilar` ve `openlayer>>quickshell:background` en el socket de eventos de Hyprland.
- Probado de verdad: apagar/encender la salida con `swaymsg output ... disable/enable` → sigue animado
  (`pruebas-nube/fondos-arranque/02-tras-reconectar-pantalla.png`). Reiniciar end-4 con la app corriendo → tapado; al llegar
  el evento (socket2 falso que imita a Hyprland) vuelve el animado (`01-end4-tapa-y-remonta.png`, arriba antes, abajo después).
  Comparación de capturas separadas 1.5 s: diferencia 0.0 cuando está tapado, 1.4-2.0 cuando se mueve.
- Sin probar: Hyprland real (que el evento llegue con ese nombre en 0.57), reinicio real de la laptop.

## Luna: botón para apagarla por completo (7 dic 2026)
- Panel con Luna conectada → clic en el botón de encendido: crea la marca `luna-apagada` y el panel dice «Apagada por
  completo» (`pruebas-nube/luna/03-boton-apagar.png`). Reiniciar end-4 con la marca: el panel sigue apagado
  (`04-apagada-tras-reiniciar.png`). Clic otra vez: borra la marca y, al correr el servicio, vuelve a conectarse.
- Sin probar: `systemctl --user disable/enable` (el contenedor no tiene systemd) y `ollama stop` con la GPU de la ZBook.
- Visto de paso: `qs -c ii ipc call luna abrir` justo después de reiniciar end-4 marcó el icono como abierto sin mostrar
  el panel; con clic sí se abre. Pendiente revisar.

## Luna más rápida (8 dic 2026, Ollama real en CPU de 4 núcleos, qwen3:8b)
- Antes: cada pregunta reprocesaba ~1300 tokens (instrucciones con la hora): primera respuesta a los 26-44 s.
- Después: tras reiniciar Luna, la primera pregunta procesó 30 tokens y empezó a contestar a los 2.6 s; la siguiente, 97 tokens.
- Voz en vivo: con dos frases, la primera se dice mientras se escribe la segunda (estado «hablando» antes del mensaje final).
- Con búsqueda (SearXNG local instalado con el `buscador.sh` nuevo): herramienta, respuesta y voz correctas.
- Sin probar: tiempos en la Quadro T1000 (en la ZBook deberían ser menores) y el «Oye Luna» con micrófono real.

## PozolPhone (8 dic 2026, end-4 real en el contenedor; KDE Connect real con un celular SIMULADO)
- Celular: `pruebas-nube/herramientas/honor_falso.py` imita a un Honor 400 por la red de KDE Connect (solo para pruebas;
  no se instala). `kdeconnectd` es real.
- Probado de verdad: estado, batería y señal, música del celular, avisos, contactos, hilos y mensajes SMS; responder un
  WhatsApp desde el desplegable llega al celular (`pozolphone/01-desplegable-avisos.png`); portapapeles en las dos
  direcciones con el origen correcto, imágenes y sin guardar lo de gestores de contraseñas
  (`02-desplegable-portapapeles.png`); llamada entrante pausa mpv; enviar un SMS desde la app (`03-app-mensajes.png`);
  QR de la página (`04-app-panel-qr.png`).
- Página Panel en Chromium con un Pixel 7 emulado: Monitor, Controles y Portapapeles (`05-pagina-panel-celular.png`); texto
  mandado desde la página llega al portapapeles de la laptop; sin código responde 403; un Origin ajeno se rechaza.
- Luna (qwen3:8b real): «¿Qué me escribió Marlene?» → `celular_mensajes` y respuesta correcta; «Contéstale…» → pide permiso
  y, al aceptar, se envía.
- Corregido: `busctl` envuelve la respuesta en una lista (rutas de dispositivo inválidas); la llamada llega como
  `callReceived`, no `ringing` (y no hay aviso al colgar: caduca a los 45 s); `playerctl -a pause` también pausaba el
  reproductor del celular (`--ignore-player=kdeconnect`); en el desplegable, `ToolbarTextField` crecía a lo alto
  (`fillHeight` por defecto); en la app, la lista de mensajes se comía el ancho y los párrafos se salían.
- Sin probar: el Honor real, fotos y archivos por SFTP, scrcpy, la segunda pantalla (wayvnc + AVNC), ufw, el servicio de
  usuario con systemd y la página en un celular de verdad.

## Spotify (8 dic 2026, end-4 real en el contenedor; Spotify SIMULADO)
- Spotify: `pruebas-nube/herramientas/spotify_falso.py` imita la API web (127.0.0.1:8799) y el MPRIS de la app (solo para
  pruebas; no se instala). `spotify.py` y el QML son los reales, con `LALO_SPOTIFY_API` apuntando al falso.
- Probado: icono junto al de música y desplegable con la fila y portadas (`spotify/01-fila.png`); playlists y abrir una
  (`02-playlists.png`); menú ⋮ y elegir playlist (`03-menu-y-elegir-playlist.png`); agregar a una playlist
  (`04-agregada.png`); quitar de una playlist (por `spotify.py quitar`, el mismo que usa el menú); buscar
  (`05-buscar.png`); reproducir desde la búsqueda: cambia lo que suena (`06-reproducir-desde-busqueda.png`); «Tus me gusta»
  y reproducir desde ahí empezando en la canción elegida (`07-tus-me-gusta.png`, `08-reproducir-desde-me-gusta.png`).
  El tamaño no cambia entre vistas.
- Corregido: los menús que tapan la vista eran translúcidos (se leía la lista de abajo): ahora son opacos.
- Instalador: `prueba_instalador.py` pasó a probar por archivo (con 18 módulos, 2^18 combinaciones globales tardaban
  más de 15 min): todas las combinaciones de los módulos que tocan cada archivo, y que los demás no lo cambian. OK.
  `instalar.py --solo spotify --simular` aplica los parches.
- Sin probar: cuenta y API reales (OAuth, Premium, `/items` frente a `/tracks`), la app de Spotify real, emojis en nombres.
- Cambio pedido por Lalo: lo que suena ocupa una sola fila del alto de una canción (portada igual que las demás, indicador,
  nombre, barra de avance dentro de la misma fila, atrás / pausa / adelante); quedan más canciones a la vista
  (`spotify/09-encabezado-compacto.png`, en pausa `10-encabezado-en-pausa.png`). Las capturas 01-08 son del diseño anterior.
  Probado: pausa cambia el indicador y el botón; adelante y atrás cambian la canción en Spotify (`playerctl`).
- Corregido: la barra de avance no se movía (Quickshell solo actualiza `position` de MPRIS al emitir `positionChanged()`);
  ahora se pide cada segundo, solo con el desplegable abierto y sonando. Medido: avanza.
- «Me gusta» y aleatorio (Spotify falso con `/me/library` y `smart_shuffle`): el corazón se llena y la API lo guarda; el menú
  pasa a «Quitar de Tus me gusta»; aleatorio apagado → encendido (también en MPRIS); con el inteligente encendido desde
  «la app» se ve ✦ y al tocarlo avisa que se apaga en la app (`spotify/11-me-gusta-y-aleatorio.png`,
  `12-menu-quitar-de-me-gusta.png`). Guía de instalación en Chromium (`13-guia-de-instalacion.png`).
- Sin probar: `/me/library` real (no se pudo leer la documentación de Spotify desde la nube; se usó lo publicado en su
  changelog de febrero de 2026: parámetro `uris`), que `xdg-open` abra la guía al terminar el instalador.
- Nombre de la canción más ancho en el reproductor de la barra (pedido por Lalo; va con el módulo Spotify): antes «Ojitos
  Lindos • Ba…», después «Ojitos Lindos • Bad Bunny, Bomba…» (`spotify/14-nombre-mas-ancho-antes-despues.png`).
  `prueba_instalador.py` OK (quitar el módulo deja el archivo idéntico).
- Corregido (visto al preparar el video): «Tus me gusta» salía vacía. La orden nueva `gusta URI` tapaba a la función que
  lee la lista (renombrada `tus_me_gusta`), y el error se escondía como «Faltan datos»: ahora los argumentos se revisan
  antes y los errores internos ya no se disfrazan. Nueva prueba: `pruebas-nube/herramientas/prueba_spotify.sh` (todas
  las órdenes contra el Spotify falso): SPOTIFY OK.
- Corregido: la app PozolPhone se abría en mosaico (pantalla completa). Regla nueva en `rules.lua` (módulo pozolphone):
  flotante y centrada, como la de fondos. Sin probar en Hyprland real (en sway se imitó con `for_window`).
- Deslizador «Ancho del reproductor de la barra» (Ajustes → Spotify, 0–320 px, predeterminado 120): probado arrastrándolo
  con el puntero en end-4 real. La barra cambia mientras se arrastra y al soltar se guarda en `spotify.json`
  (`ancho_reproductor`); 0, 120 y 320 verificados (`spotify/15-deslizador-en-ajustes.png`,
  `16-ancho-reproductor-0-120-320.png`). Detalle: si se agarra justo el punto del extremo derecho no arrastra; tocando
  la pista sí. El aviso `BarContent.qml: Unable to assign [undefined] to double` del registro es de end-4 (sale igual
  sin parches).

## Fondos: interfaz «Abanico», paletas, ajustes y atajos (9 dic 2026, Quickshell real en sway; sin Hyprland)
- Probado con la app real (`qs -c lalo-fondos`), capturas en `pruebas-nube/fondos-abanico/`: arco con la tarjeta
  elegida levantada y su paleta real (`01-abanico.jpg`); flechas con animación y fondo desenfocado que cambia
  (`02-flechas.jpg`); ↑/↓ entre pestañas, Favoritos vacío, Interactivos con shaders vivos (`03-pestanas-arriba-abajo.jpg`);
  Enter aplicó un video local: `fondo-animado.json` cambió, end-4 tomó la paleta que la tarjeta mostraba y salió
  «✓ actual» (`04-aplicado-paleta-en-end4.jpg`); panel de ajustes con interruptores, deslizador y lista de atajos
  (`05-ajustes-y-atajos.jpg`); cambio a la interfaz clásica y flechas en ella (`06-clasica-flechas.jpg`);
  `abrir.sh alternar` cierra y abre con animación (`07-super-shift-w-alternar.jpg`). Espacio (vistazo), F (favorito).
- `paleta.py`: 3 fuentes en ~2.7 s; mismos colores que end-4 al aplicar.
- Corregido: el fondo no cambiaba en videos locales cuya miniatura llega después; el aviso «vacío» no se leía sobre fondo
  oscuro; en la clásica no se marcaba la tarjeta elegida (comparaba objetos; ahora por clave). Instalador propio de la
  app: `grep -qF "-- lalo-fondos"` tomaba la marca como opción y volvía a preguntar en cada actualización (error previo).
- Nota del entorno: en sway sin pantalla una capa de end-4 retiene el teclado y las ventanas normales no reciben teclas;
  la clásica se probó con end-4 detenido. El abanico (teclado exclusivo) sí las recibe. Con wtype se pierde la primera
  tecla de cada llamada: se antepone Shift_L.
- Un diálogo de fallo de Quickshell apareció una vez al cambiar de interfaz; con experimentos controlados (cerrar con cada
  interfaz, alternar, recargar en caliente con el abanico abierto y cerrado) no se repitió: 0 fallos nuevos.
- Instalador: `prueba_instalador.py` OK (657 combinaciones, 2 modos); el instalador propio probado en una carpeta
  desechable: instala, no repite líneas al actualizar y al quitar deja los .lua vacíos.
- Sin probar: el atajo y la regla `no_anim` en Hyprland real, teclado físico, descargar y aplicar desde MotionBGs en el
  abanico, miniaturas de Wikimedia (thumb.wikimedia.org bloqueado aquí), uso de CPU del desenfoque en la laptop y en la ASUS.

## Interruptor «Modo rendimiento» en Ajustes (9 dic 2026, end-4 real en el contenedor; sin Hyprland)
- Clic real en el interruptor del panel de Ajustes (`pruebas-nube/rendimiento/01-encendido-apagado-encendido.png`):
  apagado → `modo` = normal, `rules.lua` con `blur = true` + `ignore_alpha = 0.05`, desaparece el vidrio prerenderizado
  (en sway no hay desenfoque en vivo: se ve el fondo; en Hyprland lo desenfoca él), cava se reinicia con
  `ola-cava-normal.conf`. Encendido → `modo` = optimizado, `rules.lua` idéntico al original (diff vacío), vidrio rehecho
  (`desenfoque.json` nuevo), cava con `ola-cava.conf`.
- sistema.py sin reiniciar: actualizaciones cada 2.0 s → 1.5 s al apagar (medido con marcas de tiempo).
- `comun/prueba_rendimiento.py`: el interruptor deja `rules.lua` igual que el instalador en el otro modo, en las 16
  combinaciones de módulos que tocan ese archivo, y de punta a punta en una carpeta desechable. OK. `prueba_instalador.py` OK.
- Sin probar: `hyprctl reload` con la configuración Lua real (que Hyprland tome las reglas nuevas sin cerrar sesión),
  el cambio de carga real en la ZBook y la ASUS. La app de fondos (videos y shaders) no sigue este interruptor.

## Barra: pegar el Client ID de Spotify y globos que no se cerraban (9 dic 2026, end-4 real en sway)
- Reportado por Lalo: en Ajustes → Spotify no se podía pegar el Client ID. Causa: el globo de Ajustes es una capa sin
  teclado (`WlrKeyboardFocus.None`). Ahora `OnDemand`. Reproducido con clic en el campo + Ctrl+V: antes queda vacío,
  después se pega y se guarda en `spotify.json` (`pruebas-nube/barra-globos/01-client-id-antes-despues.png`).
  Lo mismo valía para cualquier campo de texto dentro de Ajustes.
- Reportado: algunos globos no se ocultaban al hacer clic en otra parte. Los que se abren con clic (Ajustes, Fotos,
  Luna, Spotify y PozolPhone fijados, multimedia) solo se cerraban con su botón o al entrar y salir con el ratón.
  Ahora `LiquidPopup` usa `HyprlandFocusGrab` (como end-4) con la barra dentro del enganche: un clic fuera lo cierra
  y el botón sigue alternando. Además, abrir otro globo cierra el anterior (`comun/Globos.qml`): probado, Ajustes ↔
  Spotify (`02-abrir-otro-globo-cierra-el-anterior.jpg`).
- Corregido al probar: un `Connections` dentro del `LazyLoader` de `LiquidPopup` nunca se activaba; se usa una llamada
  directa al globo anterior.
- Sin probar: el cierre con clic fuera (sway no tiene el protocolo `hyprland_focus_grab_v1`; Quickshell lo avisa y no
  hace nada), y que el enganche no robe el teclado a otras ventanas en Hyprland real (solo se activa con globos abiertos
  con clic).

## Spotify «Conectar» se quedaba cargando y ecualizador con corte (9 dic 2026, contenedor)
- Spotify (captura de Lalo: autorización cargando y «Respuesta ilegible de spotify.py»). Causa: `entrar` abría el
  navegador con `subprocess.run(..., capture_output=True)`; si el navegador no estaba abierto, hereda la tubería y
  `run` espera a que se cierre: el servidor de retorno (127.0.0.1:8767) nunca atendía y la página se quedaba cargando.
  Al pulsar «Conectar» otra vez: puerto ocupado → traceback → «Respuesta ilegible». Ahora abre el navegador sin
  esperarlo, una segunda pulsación cancela la anterior (`/cancelar`) y cualquier error sale como JSON.
  Prueba nueva `pruebas-nube/herramientas/prueba_spotify_entrar.sh` (navegador falso que retiene la salida, como Chrome,
  y `spotify_falso.py` con `/api/token`): versión anterior → se cuelga y luego traceback «Address already in use»;
  nueva → ENTRAR OK (conecta; dos pulsaciones: la primera se cancela y la segunda conecta).
- Ecualizador (Lalo: al encenderlo baja el volumen y hay un corte). Medido en el contenedor con PipeWire real y música:
  la versión anterior, al apagar, detenía el servicio: el audio cambiaba de ruta y mpv se quedó sin salida y se pausó.
  Nueva: apagar = filtro transparente en caliente; apagar y encender: 0 ms de silencio, mpv sigue sonando, nodos al
  100 %. Con el ecualizador plano, el nivel con y sin filtro es el mismo (-20.5 / -20.9 dBFS, variación de la música).
  `ecualizador/prueba.py` actualizada: TODO OK.
- Sin probar en la laptop: la causa del volumen más bajo no se pudo ver. Candidatas: la versión anterior del módulo
  (atenuaba toda la señal según la banda más alta; se quitó el 5 dic), un volumen menor guardado por WirePlumber para
  los nodos del ecualizador (ahora se fija al 100 % y no se restaura), o la propia curva o el compresor.

## Spotify: el desplegable abría la app completa (9 dic 2026)
- Causa: al reproducir, si Spotify no corría se lanzaba con `--minimized` (la app de Linux no lo respeta) y, sin Premium,
  `playerctl open` (OpenUri) trae la ventana al frente. Ahora, si la ventana aparece por una orden del desplegable y antes
  no estaba a la vista, pasa al espacio «minimizadas» (Super+Alt+N) sin quitar el foco de donde estabas (`spotify.py
  _ocultar`, en segundo plano). Probado con un `hyprctl` falso (solo oculta la ventana nueva; no toca la que ya estaba a
  la vista ni la minimizada) y `prueba_spotify.sh` / `prueba_spotify_entrar.sh`: OK. Sin probar en Hyprland real.

## PozolPhone: «Fotos recientes» no hacía nada (9 dic 2026)
- Probable causa: KDE Connect de Android expone cada almacenamiento como subcarpeta del punto de montaje («Almacenamiento
  interno»…); se buscaba `DCIM/Camera` en la raíz → lista vacía sin aviso. Ahora busca en la raíz y en sus subcarpetas
  (probado con carpetas falsas: un almacenamiento directo, varios en subcarpetas, ninguno). Además avisa en claro si falta
  `sshfs`, si el plugin «Exponer el sistema de archivos» está apagado en el celular (`hasPlugin`), el error de montaje
  (`getMountError`) o si no hay fotos. El texto de la vista ya no dice que el celular pide permiso solo (no lo hace:
  se activa en la app del celular). Sin probar con el Honor real.

## Ecualizador ±18 dB y modos del RTA (9 dic 2026, contenedor)
- EQ: rango ±18 dB con la misma altura; arrastrar 49 px dio +12 dB (antes +8). `ecualizador/prueba.py`: TODO OK.
- RTA: `rta.py basico|medio|avanzado`. Tono de prueba: 1 kHz y 10 kHz a 0 dBFS en la banda correcta en ambos
  análisis; en 1/12 de octava los graves (< 60 Hz) tienen menos resolución que la banda (bins de 1.5 Hz).
- Los tres modos se dibujaron con música real en el panel (`pruebas-nube/rta-modos/modos.jpg`); la lectura bajo
  el cursor del modo avanzado funciona. Sin probar: la ventana flotante del RTA en modo fino y la CPU en la laptop.
- Hace falta reiniciar Quickshell una vez tras actualizar (tipo nuevo `RtaModo`). Contenedor restaurado.

## Ecualizador paramétrico (9 dic 2026, contenedor)
- `ecualizador/prueba.py` (TODO OK): frecuencia/Q en caliente sin systemctl; cambiar tipo reinicia; filtros apagados
  dan respuesta plana (< 0.5 dB de 20 Hz a 20 kHz); pasa-altos a 30 Hz atenúa 10 Hz; campana +9 dB mide +9 dB.
- En el panel: cambio de modo, arrastre de un punto (+9 dB a 1.4 kHz) y cambio de tipo (el filtro se reinició con
  `bq_notch`), capturas en `pruebas-nube/eq-parametrico/`. Sin probar: la rueda (el puntero virtual no tiene rueda)
  y cómo suena en la laptop. Contenedor restaurado.

## Fondos: vistas previas animadas (9 dic 2026, contenedor)
- Abanico con «Mis fondos» (2 videos descargados): dos capturas a 0.7 s difieren en 716 px dentro de la tarjeta del
  centro y en 0 en la lateral: el video corre solo en la elegida (`pruebas-nube/fondos-previa/`).
- Sin probar: la cuadrícula clásica con el ratón encima (mismo código de video) y las previas remotas de MotionBGs y
  moewalls (el reenvío del proxy no estaba activo: «Sin conexión»). Contenedor restaurado.

## Ecualizador sin cortes al cambiar modo/tipo y carpetas de fotos de PozolPhone (9 dic 2026)
- EQ: grafo con 7 biquads por filtro + `mixer` (140 bq + 20 mezcladores); PipeWire 1.6 lo carga sin errores. Con mpv
  sonando: gráfico → paramétrico (+12 dB a 1 kHz) → pasa altos 2 kHz → pasa bajos 2 kHz → gráfico: el filtro no se
  reinició (mismo pid) y mpv siguió «Playing»; el RTA midió cada cambio (p. ej. 63 Hz a -90 dB con el pasa altos).
  `ecualizador/prueba.py`: TODO OK. Sin medir: CPU en la laptop (son ~140 biquads por canal, poca carga).
- PozolPhone: el montaje de KDE Connect empieza en la raíz de Android; ahora se prueban `storage/emulated/0`, `sdcard`
  y subcarpetas aunque `/storage/emulated` no se pueda listar (simulado con permisos 111). Carpetas: DCIM, Pictures y
  sus subcarpetas, con botones para mostrar u ocultar (`fotos_ocultas` en pozolphone.json). Probado con un árbol
  simulado; la app carga sin errores. Sin probar con el Honor real.

## Ecualizador que «deja de funcionar», carpetas y visor de PozolPhone (9 dic 2026, contenedor)
- EQ: cada cambio ahora comprueba (1) que exista el nodo del filtro (si no: `reset-failed` + reinicio; antes
  `enable --now` no lo revivía si systemd lo creía activo o lo dejó en «failed»), (2) que el filtro tenga los valores
  pedidos (se leen de vuelta) y (3) que la música pase por él: si un reproductor está enlazado directo a la salida, se le
  pone el ecualizador como destino (`pw-metadata ID target.object effect_input.lalo_eq`). Reiniciar el filtro NO lo
  regresaba. Simulado: desvío de mpv y filtro muerto con kill -9; ambos se repararon al mover una perilla, mpv siguió
  sonando. Registro en `~/.cache/lalo-widgets/eq.log`; `eq.py diagnostico`. Sin saber la causa exacta en la laptop.
- PozolPhone: con un servicio falso (código real de fotos/ver/carpetas) y la app real: la carpeta desmarcada se oculta
  al instante y queda en `fotos_ocultas`; doble clic abre la foto en un visor dentro de la app (`pruebas-nube/pozol-fotos/`).
  Caché en `~/.cache/lalo-widgets/pozolphone/` (miniaturas: 14 días o 150 MB; visor: 2 días o 300 MB), se limpia al
  arrancar y como mucho cada hora; la carpeta vieja de miniaturas en `~/.local/share` se vacía.

## Ecualizador: respaldo con el grafo sencillo (9 dic 2026, contenedor)
- Lalo: «ahora el ecualizador no ecualiza» tras la versión con mezcladores. Sin diagnóstico de la laptop todavía.
  Sospecha: su PipeWire no carga el grafo de 140 biquads + mezcladores (en el contenedor, PipeWire 1.6.12, sí carga).
- Ahora, si tras reiniciar no aparece el nodo, `eq.py` crea `~/.config/lalo-widgets/eq-simple` y vuelve al grafo de
  antes (un filtro fijo por banda; cambiar tipo o modo reinicia). Probado forzando `eq-simple` con mpv: plano, +12 dB a
  1 kHz, pasa altos (63 Hz a -89 dB) y pasa bajos ecualizan. Ya no se reinicia en bucle si los valores leídos no coinciden
  (solo se registra). `eq.py diagnostico` muestra el grafo en uso y la versión de PipeWire.

## Ecualizador: los cambios no llegaban al filtro (9 dic 2026)
- Registro de la laptop (journalctl): `lalo-eq` corre sin errores y procesa audio (1 min de CPU en 53 min), pero no
  ecualiza. Causa probable: `apply_live` mandaba ~900 controles en un solo `pw-cli set-param` (~14 KB); algunas versiones
  de pw-cli arman el mensaje en un búfer fijo y lo rechazan. Antes eran ~60 (~2 KB).
- Ahora solo se mandan el nodo activo de cada banda y su mezclador (~200 controles), en bloques de 40 (< 3 KB por
  llamada); si pw-cli falla queda en `~/.cache/lalo-widgets/eq.log`. Contenedor: plano, +12 dB a 1 kHz, pasa altos
  (63 Hz a -88 dB), pasa bajos y regreso, con el mismo pid y mpv sonando. Sin confirmar en la laptop.

## App «Música»: cuatro orígenes y video oficial de fondo (17 dic 2026, contenedor)
- Ejecutado de verdad en el contenedor (sway + Quickshell 0.3.2): `qs -c lalo-musica` a pantalla completa, búsqueda real en
  YouTube Music, YouTube y SoundCloud (la red se amplió con sus hosts de búsqueda y portadas, y lrclib.net), menú de origen,
  letras reales de LRCLIB («De música ligera»), reproducir desde YouTube Music: mpv arranca, recibe la radio (25 canciones)
  y la fila aparece con portadas; modo optimizado (paneles opacos). Instalador `--solo spotify`: copia, lanzador «Música»
  y entorno con ytmusicapi + yt-dlp. `prueba_instalador.py`: OK (657 combinaciones, 19 archivos, 18 módulos).
- Elección del video oficial probada con búsquedas reales: Drake, Peso Pluma, Queen, The Weeknd, Soda Stereo, Natanael
  Cano, Karol G, Bad Bunny (Tití Me Preguntó) aciertan; «DtMF» y «Get Lucky» quedan sin video (portada).
- Corregido al probar: búsqueda de YouTube Music en español devolvía 0 canciones (ytmusicapi solo entiende inglés);
  versiones infantiles y covers elegidos como «oficiales» (ahora el canal debe ser del artista); otro mpv del sistema se
  tomaba por el de la app; `anchors { … };` inválido; portadas invisibles con máscara (ahora ClippingRectangle).
- **Datos de prueba** (no reales) en las capturas: el video de fondo de `1-video-de-fondo-prueba-local` es un fondo animado
  local puesto en lugar del video de YouTube, y la letra de `3-letras-de-prueba…` es inventada para la pista sintetizada.
- **Sin probar**: audio y video de YouTube/SoundCloud (YouTube bloquea servidores de nube: «Sign in to confirm you're not
  a bot»; los hosts de video `*.googlevideo.com` no se pueden permitir uno por uno), Spotify real, Hyprland real.
- Evidencias: `pruebas-nube/musica/`.

## App «Música»: carátulas de la lista en carrusel (17 dic 2026, contenedor)
- Ejecutado: radio real de YouTube Music (9 canciones con sus portadas reales) en el mpv de la app; para que sonara en la
  nube, cada canción se cambió por la pista local de prueba (YouTube no da el audio aquí). El carrusel se coloca en la que
  suena, «siguiente» lo desliza a la que sigue y cambia el fondo; clic en una del lado la trae al centro.
- Corregido: el carrusel empezaba en la primera canción (ahora se coloca en la que suena al llegar la lista) y la app no se
  enteraba de que mpv cambiaba de canción (ahora lo lee de MPRIS al cambiar la pista).
- Sin probar: el carrusel con Spotify real (su fila por la API).
- Evidencias: `pruebas-nube/musica/6-…` y `7-…` (antes, durante y después de «siguiente»).
- 18 dic: carátulas más juntas (las vecinas a 0.72 del ancho de la del centro; se enciman un poco). Captura `8-caratulas-juntas`.

## Mascota «Axo» (ajolote que cuelga de la barra) (22 dic 2026, contenedor)
- Qué se ejecutó: `instalar.py --solo mascota` sobre la copia de end-4 del contenedor (sway sin pantalla, Quickshell
  0.3.2); end-4 cargó el módulo sin errores de QML. `prueba_instalador.py` con el clon limpio: OK (728 combinaciones,
  19 archivos, 19 módulos). `mascota.py` probado con 16 frases (recordatorios con hora, «en N minutos», «todos los
  días», día de la semana, foco, hábitos, pendientes, orden) y con una carpeta de prueba: ordenar 38 archivos y
  deshacer regresó todo (los archivos a medias `.part` no se tocan).
- Con el ratón virtual y `wtype`: columpiarlo arrastrando, abrir el panel al pasar el mouse (gotea desde la barra),
  todas las pestañas, apagar «Dormir», cambiar de variedad de color, cambiar el color del tema de end-4 en vivo (pasa
  de verde a rosa solo), escribirle recordatorios, foco de 40 (banda y tiempo bajo el ajolote), hábito de 8 vasos con
  festejo al cumplir, ordenar y deshacer, y el aviso de un recordatorio a su hora (globo + notificación).
  Evidencia: `pruebas-nube/mascota/` (capturas y video de demostración).
- Corregido en la prueba: faltaba `import qs.modules.common.widgets`; nombres de propiedad con mayúscula (`S`); el
  panel no se enteraba de los cambios de `datos.json` (mascota.py lo reemplaza de un jalón: ahora se vuelve a leer
  tras cada orden); columna izquierda del panel a todo lo ancho; botón «Ordenar» fuera de la vista con muchos tipos.
- Visto en la prueba: con el grabador de video corriendo y end-4 recién reiniciado, el primer paso del mouse no abrió
  el panel (el contenedor iba muy cargado: dibujo por software). Sin grabar funcionó siempre. Revisar en la laptop.
- **Sin probar**: que siga el mouse fuera del panel (socket de Hyprland), batería (UPower no corre en el contenedor) y
  temperatura reales, Luna recibiendo lo que el ajolote no entiende, Hyprland real.

## Capa de Lalo para Android (`android/`, APK) (22 dic 2026, emulador)
- Qué se ejecutó: `sh android/compilar.sh` (Gradle 8.14.3, AGP 8.7.3, Kotlin 2.0.21 + Compose; minSdk 26, target 35):
  prueba unitaria `EntenderTest` OK (las 26 frases dan lo mismo en Kotlin que en `mascota.py`) y `dist/lalo-capa.apk`
  (1.2 MB, firmado). Instalado en un emulador **Android 9** (Pixel 3, 1080x2160, sin KVM: lento) como pantalla de inicio.
- Con toques y texto por `adb`: Axo colgado del centro de la barra de vidrio, su panel líquido (Hoy, Foco, Pendientes,
  Rachas, Orden, Estilo), escribirle «recuérdame pagar la luz mañana a las 9» (lo anota), «recuérdame estirarme en 3
  minutos» (a su hora llegó la notificación «Avisos de Axo», vista en `dumpsys notification`), «foco de 40 en la tesis»
  (banda y cuenta atrás), «8 vasos de agua» (hábito; al llegar a 8/8 festeja y cuenta la racha), ordenar 19 archivos de
  prueba de Descargas por tipo y deshacer (regresaron los 19), menú de apps estilo Windows 11, Sistema, Multimedia (sin
  sesión), Ajustes (secciones plegables) y Fondos. Sin errores en logcat.
- Corregido en la prueba: el panel de Axo cortaba la caja de texto (altura fija → flexible); el teclado tapaba la caja
  (ahora el contenido sube y el dock se esconde con el teclado); las 6 pestañas no cabían (ahora icono + nombre, todas a
  la vista; las capturas 01-06 son de antes del cambio); Multimedia abría a la derecha (su pastilla está a la izquierda);
  Axo asomaba encima del menú de apps (ahora se sube); temperatura «0.0 °C» cuando el celular no la reporta (se oculta);
  en Android 9 o menor «Orden» no pedía el permiso de escritura.
- Falló: el emulador Android 14 se reiniciaba sin parar (ANR del sistema sin aceleración); se usó Android 9.
- **Sin probar**: Wallhaven dentro del emulador (el emulador sale por IP y el proxy de la nube solo acepta nombres; la
  API sí responde desde el contenedor con los mismos filtros), Material You y desenfoque de ventana (Android 12+),
  música real (MediaSession), dictado por voz, el Honor real (MagicOS: ahorro de batería puede retrasar alarmas).
- Evidencias: `pruebas-nube/android/` (16 capturas y `resumen.png`).

### v2: inicio de verdad, página de Sistema e isla (22 dic 2026, mismo emulador Android 9)
- Pruebas unitarias OK: `EntenderTest` y `RejillaTest` (carpetas, dock, widgets que no se enciman, páginas, secciones).
- Con toques por `adb`: páginas; carpeta al soltar una app sobre otra; menú de mantener presionado; carpeta abierta; mover un
  widget; anclar «Almacenamiento» desde Sistema; agregar «Calendario» (creó página al no caber) y el reloj de otra app (con el
  permiso de Android); menú de tamaño; foco en la isla y su notificación con cuenta atrás; isla en reposo, con foco y abierta;
  deslizar para el menú; tema claro y oscuro. El acomodo y el foco se conservaron al reinstalar encima.
- Corregido: la app se cerraba al abrir (estado de Compose creado en otro hilo; ahora nace en `Capa.kt`); Axo redibujaba
  siempre a todos los cuadros (ahora ~20 por segundo y se detiene fuera del inicio); Android se quedaba con el toque de la isla
  en reposo; el aviso perdía el texto al desvanecerse; el buscador de Google caía en «Video».
- Descartado: «modo avanzado» con `DUMP` por adb; SELinux niega `cpuinfo` a las apps aunque tengan el permiso.
- **Sin probar**: el Honor (isla contra la cámara, cápsula de MagicOS, núcleos, GPU), música en la isla (la app de música del
  emulador no publica sesión), cambiar tamaño con los botones, borrar arrastrando a «Quitar», arrastrar a otra página y al dock
  (la lógica sí tiene prueba), globitos con notificaciones reales y la pregunta de inicio de Android 10+.
- Evidencias: `pruebas-nube/android/v2/`.

### v3: arañita con sensor, acomodar y estirar (22 dic 2026, mismo emulador)
- Pruebas unitarias OK (`RejillaTest`: 12, `EntenderTest`: 1).
- Por `adb`: inclinación con el acelerómetro simulado (cuelga hacia el lado que baja); app del inicio a la barra de abajo y
  las demás se recorren; estirar una carpeta a 2x2 desde la esquina (caben 9 apps, se abren directo); «Acomodar iconos» y mover
  sin mantener presionado; de la barra a una carpeta; panel y Estilo con el selector de personaje.
- Corregido: el péndulo giraba al revés del dedo (**en Linux `Mascota.qml` usa la misma fórmula; falta comprobarlo y
  corregirlo**); con el sistema atorado un toque largo abría la app en vez del menú.
- **Sin probar**: el sensor del Honor real, sacudir para marearla, estirar widgets y apps (solo la lógica), arrastrar a otra página.
- Evidencias: `pruebas-nube/android/v3/`.

### v4: elegir mascota y ajolote rediseñado (22 dic 2026, mismo emulador)
- Pruebas unitarias OK. Por `adb`: mantener presionado un hueco → «Elegir mascota» abre Estilo con una tarjeta por personaje;
  al tocar Ajolote cambia el que cuelga de la isla, y cada uno conserva su nombre.
- Ajolote nuevo: cabeza ancha, tres branquias con plumitas por lado, cola con aleta, patitas con dedos.
- **Sin probar**: el Honor real.
- Evidencias: `pruebas-nube/android/v4/`.

## Mascota de Linux: arañita, ajolote rediseñado y selector (22 dic 2026, contenedor Arch con sway)
- Ejecutado en end-4 real, en modo optimizado y normal: arañita colgando, panel, Estilo con las dos tarjetas (el clic cambia
  el personaje, el nombre y el hilo), arrastrar y soltar. Sin errores de la mascota en el registro de Quickshell.
- Corregido: al arrastrar, el dibujo giraba al lado contrario del mouse.
- CPU de end-4 completo con dibujo por software y música: 36-41 % antes, 40-41 % ahora (en la laptop, con GPU, falta medir).
- `prueba_instalador.py`: OK, 728 combinaciones.
- **Sin probar**: la laptop, Hyprland (seguir el mouse con la mirada) y ver a la arañita trepar por su hilo.
- Evidencias: `pruebas-nube/mascota-v2/`.

## Dock derecho, tablero, física, carpetas y multitarea (22 dic 2026)
**Android (emulador Android 9), APK 0.6.** Pruebas unitarias OK (física, rejilla, entender).
- Por `adb`: ordenar dentro de una carpeta y sacar un icono al inicio; lengua de Memoria, Volumen y Foco; panel de herramientas;
  página Sistema; Recientes; elegir pareja y abrirla en pantalla dividida desde la lista guardada; jalar y lanzar el ajolote.
- Corregido: al dividir, el orden salía mal si la app tardaba en abrir (ahora espera a que esté al frente).
- **Sin probar**: el Honor 400 y MagicOS (gestos, dividir, ajustes restringidos), Android 12L+, ordenar las herramientas
  arrastrando, dividir sin el servicio, bloquear y capturar, y «subir y sostener» para Recientes: el emulador dibuja por software
  (600-750 ms por cuadro, igual con la 0.5) y toma cualquier deslizamiento como toque largo. La fluidez se mide en el celular.

**Linux (contenedor con sway).** `prueba_instalador.py` OK, 864 combinaciones.
- Ejecutado: dock en modo optimizado y normal, lenguas de Procesador, Memoria, Volumen, Foco, Música y Red, modo Fijo, ordenar arrastrando (se guarda),
  esconderse y asomarse, panel de Sistema nuevo, jalar y lanzar arañita y ajolote.
- Corregido: el panel de Sistema no tenía vidrio en modo optimizado; texto secundario ilegible en tema claro; en modo Fijo
  el dock recortaba la barra de arriba.
- «Esconderse con ventanas» se forzó en la copia de prueba: sway no informa las ventanas a Quickshell como Hyprland.
- **Sin probar**: la laptop, Hyprland, batería, temperatura y brillo (no hay en el contenedor), Pendientes y los
  botones de captura, bloquear y apagar.
- Evidencias: `pruebas-nube/tablero/`.

## Multitarea mejorada (22 dic 2026)
**Android 0.7 (emulador Android 9).** Ejecutado: pestaña de la orilla sobre Ajustes y la calculadora, panel «Cambiar a», abrir otra app
desde ahí, «dividir» (calculadora arriba, WebView abajo) con la pareja guardada, tarjetas de Recientes.
- Corregido: el panel se quedaba encima al apretar Inicio; al reiniciarse el servicio, la copia vieja borraba la referencia de la nueva.
- `uiautomator dump` apaga los servicios de accesibilidad: no usarlo al probar la pestaña.
- Al dividir, Ajustes del emulador se cerró una vez por un fallo suyo (Bluetooth inexistente).
- **Sin probar**: el Honor y MagicOS; jalar y mover la pestaña con el dedo, y quitar tarjetas deslizando (el emulador no distingue
  deslizamientos); captura y bloquear; que no estorbe al gesto de «atrás»; ocultarse al girar o bloquear.

**Linux (contenedor con sway).** Lengua «Ventanas» del dock: lista de tres terminales, cambiar con clic, reordenarse por uso y cerrar con
la cruz. **Sin probar**: Hyprland y la laptop, clic de en medio y «Ver todas» (la vista general de end-4 necesita Hyprland).
- Evidencias: `pruebas-nube/multitarea/`.

## La mascota se asoma a chismosear (23 dic 2026)
**Android 0.8 (emulador Android 9).** Ejecutado con el ajolote: en el inicio (detrás del dock y por la izquierda, luego vuelve a colgarse), sola sobre
Ajustes de Android en «Normal» y «Mucho», botón «Que se asome ahora», y tocarla (desaparece). **Sin probar**: el Honor, «No molestar», girar o bloquear
con la mascota afuera, y si alguna app (bancos) se queja de algo encima.

**Linux (contenedor con sway).** Ajolote por las tres orillas, encima de una terminal; arañita por abajo; clic (sorpresa y se esconde); la frecuencia se guarda.
- Corregido: de lado se le veía la cola y una manita le tapaba un ojo.
- **Sin probar**: Hyprland y la laptop; que se quite con pantalla completa; la espera automática (se llamó por IPC).
- Evidencias: `pruebas-nube/chismosa/`.

**Android 0.9.** Lalo reportó en el Honor que no salía sobre otras apps, ni pidiéndolo. Error encontrado: si se pasaba por el inicio, este gastaba el pedido
y no quedaba para la app; y un intento fallido no se repetía. Ahora el pedido de fuera es aparte e insiste; «No molestar» ya no la detiene de fábrica (posible
causa de que tampoco saliera sola: el Honor estaba en silencio; sin confirmar). Repetido en el emulador el recorrido botón → inicio → otra app con «No molestar»
activo: sale; y sola con «Mucho» sobre la calculadora. **Sin probar**: el Honor; el texto debajo del botón (no se alcanzó a ver en pantalla).

## Casa de la mascota: cuidados, comida, juegos y la misma en celular y laptop (23 dic 2026)
**Lógica.** `mascota/prueba.py` (13 casos, mezcla, servidor de enlace por UDP y TCP, código equivocado, premios) y `VidaTest.kt` con los mismos casos: Python y Kotlin
dan lo mismo. Instalador: 864 combinaciones.

**Linux (contenedor con sway).** Ejecutado con el mouse: arrastrar y tocar comida, «ya no me cabe», ojo y panza, baño completo, apagar la luz, poner adornos, los dos
juegos (premio, récord y pantalla final en Atrapar), casa del ajolote y de la arañita, código en Estilo. «Repíteme» con un tono de 300 Hz como voz: lo devuelve en 465 Hz.

**Android 0.10 (emulador Android 9).** Arrastrar comida, tocarla, luz, baño completo, adornos (lista), los dos juegos (Atrapar hasta la pantalla final), permiso del micrófono y «Te escucho».

**Enlace.** Emulador ↔ contenedor con el código real: la pirámide puesta en Linux apareció en el celular y las conchas se sumaron (2 + 1 = 3 en los dos).

- Corregido: el campo del código se comía letras con el teclado de Android; el baño contaba pocas burbujas con movimientos rápidos; si el puerto está ocupado, Linux
  reintenta y lo dice; la mascota se salía del cuadro en el columpio; pista ilegible sobre la telaraña.
- **Sin probar**: el Honor y la laptop; que el celular encuentre solo a la laptop en una wifi real (en el emulador hubo que escribir la IP); «Repíteme» en Android con voz
  (sin audio en el emulador) y con un micrófono de verdad en Linux; Hyprland; que cambie de personalidad con días de uso.
- Evidencias: `pruebas-nube/casa/`.

## Versión de Windows (23 dic 2026)
**Windows Server 2025 (máquina de GitHub Actions), 20 de 20.** Instalar con PowerShell 5 sin administrador, abrir, barra de Windows oculta y área de trabajo
reservada, ventanas normales/mosaico/columnas, atajos (Win+→, Win+D), los botones de Ajustes pulsados con el ratón, paneles de end-4 y de la colección, Fondos
(MotionBGs), shader detrás de los iconos, Música (búsqueda real y audio de YouTube abierto, con letra), sistema, tareas, terminal; cerrar y desinstalar deja la
barra, el fondo y el tema como estaban.
- Corregido en el camino: bloqueo al abrir Ajustes, vidrio sin fondo, CPU/RAM en 100 %, fondo animado que tapaba los iconos.
- **Sin probar**: los equipos de Lalo; Windows 10 y 11 de escritorio; sonido real y volumen, reproductores de otras apps, Bluetooth, brillo, batería, ecualizador,
  varias pantallas, escala distinta de 100 %, cuenta de Spotify, gasto de CPU y batería, antivirus/SmartScreen.
- Evidencias: `pruebas-nube/windows/`.

## Actualizaciones desde Ajustes y barra de Windows (28 dic 2026)
**Linux (contenedor con sway).** `novedades/prueba.py`: firma cambiada, huella distinta, versión más vieja y `.py` con error se rechazan; un archivo cambiado a mano se
respeta; instala, vuelve idéntico y se repone de un corte. Con Quickshell real (23 dic): versiones rotas a propósito regresan solas y la interfaz se reabre si se cierra.

**Android (GitHub Actions, Android 14 y 16).** En *Automáticas*: rechaza las falsas, espera a que se apague la pantalla, se instala sin preguntar y conserva los datos.
En Android 9 (emulador local), con toques: Ajustes → Actualizaciones → «Buscar ahora» → «Instalar» → confirmar; pasó de 0.900 a 0.901.

**Windows (GitHub Actions: Server 2022, Server 2025 y Windows 11).** Lalo reportó que no salía **ninguna** barra. La falla **no se pudo reproducir**: en las tres máquinas la barra
sale. Sí se encontró el defecto que lo hacía posible: la de Windows se ocultaba antes de saber si la nuestra se veía. Corregido: se oculta solo cuando la nuestra está
comprobada en el monitor; si no, se prueba con otras dos formas de dibujar, y vuelve si los widgets se traban, se cierran a la fuerza o no cargan (todo provocado y
probado). También: una copia trabada ya no impide abrir otra, y capas invisibles de pantalla completa ya no esconden la barra. Escala 125 %, carpeta con espacios y eñes.
- **Sin probar**: una tarjeta de video real (las máquinas dibujan por software), dibujo con OpenGL, el equipo de Lalo, el Honor.
- Evidencias: `pruebas-nube/novedades/`.

## Dock de abajo en Windows y ajustes que no se guardaban (28 dic 2026)
- **Falla de Lalo:** en Windows no salía el dock de abajo. Causa: end-4 lo trae apagado (`dock.enable: false`) y con apps de Linux; nadie lo encendía.
- **Corregido:** se enciende una vez, también con la configuración ya creada; fijo, con el Explorador y las apps ancladas en Windows.
- **Defecto encontrado:** en Windows ningún ajuste de end-4 se guardaba (PySide no entregaba la señal de cambio al objeto que la emite); se perdían al cerrar.
- **Sin probar:** su equipo, varias pantallas y apps ancladas de la Store (no se copian solas).

## Android 0.18: apps nuevas al inicio y arranque lento (29 dic 2026)
- **Pedido:** las apps recién instaladas se ponen solas en el inicio (Ajustes → Pantalla de inicio; encendido de fábrica).
- **Falla de Lalo:** tras actualizar a la 0.13 el inicio tardó mucho en aparecer. En cada regreso al inicio se dibujaban los iconos de todas las apps (y no salía
  ninguno hasta el último) y se difuminaba el fondo desde cero, dos veces al abrir; recién actualizada, además, Android corre la app sin precompilar.
- **Corregido:** iconos y vidrio quedan guardados (`apps.bin`, `vidrio.png`) y solo se rehace lo que cambia; sin nada guardado salen primero los del inicio; se
  adelantan en `Capa.onCreate`; perfil de precompilado propio (`baseline-prof.txt`). El tiempo queda en el registro: `adb logcat -s Capa`.
- **Sin probar:** el Honor, con sus apps y su tema de iconos.

## Kali en los tres sistemas (29 dic 2026)
- **Linux real** (Ubuntu de GitHub, Podman sin root + Distrobox): crear, instalar `nmap`, usarlo y quitar todo. Tamaños que reporta apt: de fábrica 3.1/11.8 GB,
  grande 6.2/21.8, todo 14.1/42.4 (descarga/instalado).
- **Windows real** (Server 2025 de GitHub, que ya trae WSL): lo mismo en WSL 2. La oferta sale una sola vez y en su consola.
- **end-4 en el contenedor** (sway): sección en Ajustes y la terminal que se abre sola unos 2 minutos después.
- **Defecto encontrado y corregido:** `wsl.exe` se comía los `$` del guion; `apt` se detenía y aun así decía «Listo». Ahora el guion viaja en base64 y se comprueba
  que el paquete haya quedado instalado.
- **Sin probar:** instalar el paquete completo; CachyOS y Hyprland de Lalo; Windows sin WSL (permiso de administrador, reinicio y continuar); Termux en el Honor.

## Android 0.22: Noticias, Spotify, Fotos, Ola, fondos animados y Kali (29 dic 2026, emuladores 14 y 16)
- **Probado:** noticias reales (5 de 7 fuentes, 80 notas con foto), elegir una foto con el selector de Android, Spotify **simulado** (permiso, fila, playlists, tocar),
  los cuatro fondos animados puestos desde el panel, los pasos de Kali y las actualizaciones. Sin cierres.
- **Una vez, en Android 14:** el aviso de app desinstalada tardó más de un minuto en quitarla del inicio (se corrigió sola al volver al inicio). No se repitió; la prueba
  ahora guarda un diagnóstico si vuelve a pasar.
- **Sin probar:** el Honor, una cuenta real de Spotify, la ola con sonido real, el gasto de batería de los fondos animados y Kali dentro de Termux.

## Seguridad: herramientas directas en cada sistema, en lugar del Kali aparte (29 dic 2026)
- **Pedido de Lalo:** solo las herramientas, sin sistema completo. Se quitaron el contenedor, WSL y NetHunter.
- **Linux real** (Arch de GitHub Actions, con BlackArch): cada categoría **instalada completa**, y todos los nombres revisados. Salieron 9 que no existen o vienen rotas
  (`cloud-enum`, `osrframework`, `caido`, `driftnet`, `wmi-client`, `steghide`, `oletools`, `shed`, `truecrack`) y `sentrypeer`: fuera del catálogo. Quedan 476.
- **Windows real** (Server 2025): los 47 nombres existen en winget o Scoop; instalar, usar y quitar 5 (`nmap`, `ffuf`, `jadx`, `hashcat`, `subfinder`).
- **Termux real** (contenedor x86_64): existen los paquetes (`proxmark3` solo en ARM, como los celulares); `nmap`, `dirb` y `sqlmap` instalados y ejecutados.
- **end-4 en el contenedor** (sway): sección en Ajustes, elegir por categoría o una por una, y el menú que se ofrece una sola vez.
- **Defecto encontrado y corregido:** en Windows, al quitar, no encontraba Scoop recién instalado para quitar lo suyo. Nmap abre su propia ventana de desinstalar: ahora se avisa y se vuelve a revisar.
- **Android 14 y 16** (emuladores): sección hasta el final, sin fallas. Antes falló varias veces en Android 16 por la prueba, no por la app: deslizaba muy poco y contaba los
  iconos antes de que el inicio quedara guardado; el panel sí avanza con cada arrastre (medido).
- **Sin probar:** CachyOS y Hyprland de Lalo; que cada una de las 476 funcione al abrirla (solo que instalan); las otras 42 de Windows; Termux en el Honor; tarjetas
  wifi, Bluetooth o radio reales.
