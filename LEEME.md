# Colección de widgets de Lalo (CachyOS + Hyprland + end-4)

## Modos del instalador (rama `lalo/ligera`): normal u optimizado
- Menú principal: **1) Primera instalación** (elige modo → ¿paquetes básicos? [No por defecto] → módulos recomendados del
  modo), **2) Actualización** (modo, Enter = el actual → lista de módulos con «al día» / «N archivo(s) por actualizar» /
  «sin instalar»; «u» pone al día los instalados), **3) Solo el menú de apps**, **4) Más opciones** (simular, quitar,
  respaldos, comandos sudo, paquetes básicos).
- Opción **4) Fondo pixel art morado rosa**: descarga el original 4K de Wallhaven (9mjoy1, autor en ArtStation EaDPkK),
  comprueba su sha256, lo guarda en `~/Imágenes/Wallpapers/lalo-pixel-morado-rosa.png` y lo aplica con `switchwall.sh`;
  luego fija el color `#d790b3` (primario `#884b6b`) para que la combinación salga idéntica; «Fondo» en Ajustes → Colores lo vuelve automático.
- Paquetes básicos (comandos que ejecuta Lalo): pacman → loupe, gnome-calculator, spotify-launcher, celluloid,
  file-roller, gnome-text-editor, papers, noto-fonts-emoji; AUR (paru) → brave-bin, localsend-bin y la suite Craft
  (artcraft-photocraft/vectorcraft/lightcraft/filmcraft-prebuilt/soundcraft/pdfcraft-bin, versiones tempranas).
- **Interruptor «Modo rendimiento»** (Ajustes, arriba; 9 dic 2026): encendido = modo optimizado (ASUS), apagado = modo
  normal (ZBook), en vivo y sin reinstalar. Solo cambia lo que genera carga, no los módulos instalados:
  `~/.config/lalo-widgets/rendimiento.py on|off|estado` (lo instala «apariencia») escribe el modo, cambia las reglas de
  desenfoque de las capas en `hypr/custom/rules.lua` (las mismas que pone el instalador en cada modo) y hace
  `hyprctl reload`. El QML (`comun/Modo.qml`) ya vigilaba el archivo; ahora además el vidrio prerenderizado se rehace
  al encender, la ola reinicia cava con su configuración, y sistema.py, tareas.py y pozolphone.py leen el modo en cada
  vuelta (antes solo al arrancar). Prueba: `python3 comun/prueba_rendimiento.py RUTA/dots/.config`.
- El instalador pregunta el modo la primera vez (opción 7 para cambiarlo) y lo guarda en `~/.config/lalo-widgets/modo`.
  Si ya había módulos instalados sin modo (instalador anterior, la ZBook), queda en **normal**.
- **Normal** (ZBook): desenfoque en vivo de Hyprland, refrescos rápidos (sistema 1.5 s/3 s, tareas 2 s, reproductor
  0.25 s, batería 30 fps, cava 30 fps). Recomendados: ventanas, apariencia, sistema, multimedia, ecualizador, terminal,
  fotos, ola, tareas, menú, fondos, Luna, Spotify, PozolPhone.
- **Optimizado** (ASUS): vidrio prerenderizado (`comun/Modo.qml` lo activa), refrescos bajos. Recomendados: los de abajo (Spotify y PozolPhone también).
- Cualquier módulo se instala en los dos modos (★ = recomendado; «r» instala los recomendados). Terminal y Noticias
  pueden ir juntas: la primera ocupa el lugar de la IA y la otra va a su lado.
- Opción 6: **solo el menú de apps** (lleva su copia de `comun/`; no cambia la apariencia de end-4).
- Menú de apps: **Super+Z** o el botón de apps de la barra (junto al de la barra izquierda). Super vuelve a ser de end-4.
- Ajustes: deslizador **Desenfoque** (rehace la imagen prerenderizada) y sección **Colores** (muestras, tono, intensidad;
  «Fondo» vuelve a los colores del fondo; los deslizadores siguen al color actual). Aplica con `switchwall.sh --color`.

## Rama `lalo/ligera` (ASUS F556UA: i5-6200U, HD 520): versión optimizada y "girly"
Sin ecualizador ni terminal (borrados) ni el módulo 10 de fondos. Módulos nuevos o cambiados:
- **noticias**: pestaña "Noticias" (ícono corazón) en lugar de la IA; RSS de Vogue/Glamour México, Elle, Cosmopolitan,
  ¡Hola!, Quién, Infobae Teleshow (`noticias/noticias.py`, caché 30 min). Fuentes propias: `~/.config/lalo-widgets/noticias-fuentes.json`.
- **menu**: menú de apps estilo Windows 11 al centro (tecla Super); fila de ventanas minimizadas; buscar.
- **botones**: minimizar/maximizar/cerrar sobre cada ventana (plugin hyprbars vía hyprpm; Super+Alt+N muestra las minimizadas).
- **rosa**: `switchwall.sh` pasa a matugen un rosa derivado del fondo (`rosa/rosa.py`).
- **apariencia**: desenfoque PRERENDERIZADO (`comun/desenfoque.py`, `Desenfoque.qml`, `Vidrio.qml`): una imagen fija que
  se rehace solo al cambiar el fondo; Hyprland ya no desenfoca en vivo (blur false en las capas). Barras laterales, menú y
  popups líquidos la usan. Con fondo animado: se rehace con el cuadro visible cuando las ventanas tapan el escritorio.
- **fondos**: la app de fondos animados (antes instalador aparte) entra en el instalador único; lanzador "Fondos de pantalla".
- **iconos**: Papirus-Light con carpetas rosas (papirus-folders, AUR); guarda y restaura el tema anterior.
- **chrome**: `~/.config/chrome-flags.conf` (Wayland, VA-API) + Chrome (AUR) como predeterminado.
- Refrescos más bajos: sistema 2 s/6 s, tareas 3 s, posición del reproductor 0.5 s, batería 20 fps, cava 24 fps.
- Probado en la nube (end-4 real en sway): noticias (RSS de prueba), menú, tema rosa, vidrio en barras/menú/reproductor,
  iconos Papirus, pasos del instalador de fondos/iconos/chrome. SIN probar: Hyprland real (hyprbars, minimizar, blur off),
  carpetas rosas, Chrome/VA-API, fuentes reales de noticias (la red de la nube las bloquea), barra vertical o abajo con el vidrio.

## Instalador
- Descargar `dist/lalo-widgets-instalador.sh` y, en fish: `sh ~/Descargas/lalo-widgets-instalador.sh`
- Desde la terminal (fish), rama `lalo/ligera`:
  `curl -fL -o ~/Descargas/lalo-widgets-instalador.sh https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-widgets-instalador.sh`
  y luego `sh ~/Descargas/lalo-widgets-instalador.sh`
- **Instalador maestro (CachyOS recién instalado con KDE):** «1) Primera instalación» comprueba si está end-4; si no,
  lo descarga en `~/.cache/lalo-widgets/dots-hyprland` (commit `21733c3`, el de las pruebas) y abre su instalador
  oficial (`./setup install`, como usuario; él pide la contraseña de sudo y hace preguntas: responder «y»). Después
  sigue con modo, paquetes básicos, módulos y comandos sudo. Al final: cerrar sesión de KDE y elegir «Hyprland» en SDDM.
  También en «Más opciones → 9) Instalar o reparar end-4». KDE no se borra.
- Luna (`asistente/`) todavía **no** va en el paquete: el instalador oculta los módulos cuyos archivos no vienen.
- Crea el lanzador "Instalador de widgets de Lalo" (menú de apps) y abre el instalador en una terminal
- Instalar por módulo (orden en la rama ligera: ventanas, apariencia, sistema, multimedia, noticias, fotos, ola, tareas, menu,
  botones, rosa, fondos, iconos, chrome), simular, quitar,
  comandos sudo (de sudo-al-final.txt, solo los que faltan), estado y restaurar respaldo
- Para regenerarlo: `python3 empaquetar.py`

## Pruebas reales en la nube (5 dic 2026): ver PRUEBAS-NUBE.md
- Quickshell 4f508be + end-4 21733c3 en sway sin pantalla: la colección carga y se dibuja (capturas en pruebas-nube/capturas)
- Corregido: `icon` → `simbolo` en EqPanel/MediaView y `top` → `cima` en LiquidDrop (propiedades FINAL en Qt 6.12);
  punto del deslizador fuera del panel en AjustesPanel
- Sin probar: todo lo de Hyprland (no arranca sin GPU), desenfoque, PipeWire/EQ real, MPRIS, letras, bandeja, USB

## Regla para todos los widgets
- ANULADO: sin widgets propios en el escritorio. */qml/*DesktopWidget.qml se conservan, pero no se instalan ni se cargan
  (parches.familia ya no los añade; sin botones "escritorio" en los paneles)
- EXCEPCIÓN autorizada por Lalo: el widget de fotos (fotos/qml/FotosEscritorio.qml). Usa la base comun/DesktopWidget.qml,
  que por eso sí se instala
- Colores tomados del tema de end-4 (Appearance), que cambien en vivo; sin colores fijos

## 1. ecualizador (código listo, SIN probar en el equipo)
- qml/*  -> ~/.config/quickshell/ii/modules/ii/ecualizador/
- eq.py  -> ~/.config/lalo-widgets/eq.py  (luego: python3 eq.py write)
- rta.py -> ~/.config/lalo-widgets/rta.py  (analizador; usa numpy del venv de end-4 y pw-record)
- lalo-eq.service -> ~/.config/systemd/user/ ; systemctl --user enable --now lalo-eq
- parches: ver parches.py en la raíz (común a toda la colección)
- Estilo: vidrio translúcido (EqPanel.glass = 0.55) con desenfoque de Hyprland
- Barra: apertura "líquida" fusionada con la barra (BarEq.qml); video_previa.py genera la simulación
- Compresor SC4 (paquete swh-plugins, pacman); cadena EQ -> compresor. Sin el plugin, el EQ funciona igual
- Botón de encendido (9 dic 2026): apagar deja el filtro transparente en caliente (ganancias 0, compresor 1:1) y el
  servicio sigue corriendo: el audio no cambia de ruta, sin corte. Solo se arranca el servicio si no corría. Los
  nodos del ecualizador van sin volumen restaurado por WirePlumber (`state.restore-props = false`) y al encender se
  ponen al 100 %. Antes: `systemctl --user disable --now lalo-eq` (corte al cambiar de ruta).
- Icono en la barra a la izquierda de los indicadores de CPU/memoria (grupo central izquierdo); se abre al pasar el mouse
- Ecualizador gráfico de ±18 dB (antes ±12) con el mismo recorrido: más sensible.
- Modo **paramétrico** (píldora «Gráfico/Paramétrico» junto a las pestañas): 10 filtros con tipo (campana, shelf de
  graves/agudos, pasa bajos/altos, muesca, pasa banda), frecuencia, Q y ganancia. Arrastrar un punto cambia frecuencia y
  ganancia; rueda sobre el punto o el deslizador «Ancho (Q)» cambia la Q; doble clic lo activa o desactiva. Frecuencia,
  Q y ganancia van en caliente, y también el tipo y el modo (9 dic: cada filtro tiene los 7 tipos en paralelo y un
  `mixer` que deja pasar uno; antes se reiniciaba `lalo-eq` y el reproductor se detenía). Al actualizar desde la versión
  anterior se reinicia una sola vez. Estado en `eq.json` (`modo`, `param`).
- RTA con tres modos (píldora junto a los botones, se guarda en `rta.json` como `modo`): **Básico** (tercios de
  octava), **Medio** (1/12 de octava relleno, línea de picos y «Pico: Hz, dB») y **Avanzado** (línea instantánea
  + promedio de ≈1 s, rejilla de frecuencias y lectura de Hz/dB bajo el cursor). `rta.py MODO`.
- Analizador RTA (tercios de octava 20 Hz–20 kHz, dBFS, picos retenidos) del audio ya ecualizado. Botones: mostrar/ocultar,
  ventana flotante ("Analizador RTA", regla flotante en hypr/custom/rules.lua) y siempre al frente (capa Overlay
  "quickshell:lalo-rta", encima incluso de pantalla completa; se arrastra por la cabecera y cambia de tamaño por la esquina).
  rta.py solo corre mientras se ve. Estado en ~/.config/lalo-widgets/rta.json. RtaVentana se carga desde la familia (parches.familia)
- Probado: encendido/apagado con systemctl y pw-cli simulados, curva/preamp, generación de configuración, parches sobre end-4 21733c3
- Sin probar: QML, compresor real, filtro PipeWire, filter.smart, animaciones, MPRIS, desenfoque, orden de capas
- Corregido (6 dic 2026, medido en la nube con PipeWire 1.6.12 / WirePlumber 0.5.19):
  - El RTA mostraba el audio SIN ecualizar: con filter.smart, WirePlumber desvía cualquier captura del monitor de la
    tarjeta a la entrada del ecualizador. rta.py ahora crea su captura sin conexión automática y la enlaza a mano
    (pw-link) al monitor de la salida por defecto, o a la salida del filtro si se eligió «Ecualizador» como salida;
    revisa cada 2 s si cambió la salida.
  - Frecuencias del RTA: con FFT de 8192 un tono de 31 Hz encendía 25, 31.5 y 40 Hz. Ahora los graves (< 250 Hz) usan
    FFT de 32768 (1.5 Hz por bin); cada tono de 20 Hz a 16 kHz cae en su tercio de octava, vecinas < -45 dB.
    Las bandas ya no comparten bins.
  - El filtro en sí estaba bien: cada banda (31…16k) sube exactamente en su frecuencia y la curva medida con tonos
    coincide con la calculada (diferencia < 0.05 dB). Antes un preamp bajaba todo lo que subía la curva (Bass: -7 dB);
    se quitó (6 dic): cada banda sube o baja sola y las demás quedan igual. Con subidas grandes y música muy alta
    puede recortar; el compresor del panel lo evita.

## Común
- comun/*.qml -> ~/.config/quickshell/ii/modules/ii/lalo/  (ventana líquida)
- parches.py: todos los cambios a end-4 (rutas relativas a ~/.config), marca "// lalo"

## 2. multimedia (código listo, SIN probar en el equipo)
- qml/* -> ~/.config/quickshell/ii/modules/ii/multimedia/ ; lyrics.py -> ~/.config/lalo-widgets/lyrics.py
- Sustituye MediaControls de end-4 (línea desactivada, se restaura al quitar). Conserva Super+M
- Abre al pasar el mouse por la canción de la barra. Letras de lrclib.net. Requiere cava
- Probado: limpieza de títulos, LRC, selección y caché con LRCLIB simulado; parches
- Sin probar: QML, LRCLIB real, Spotify/YouTube reales, cava

## 3. terminal (motor probado con tmux real; interfaz SIN probar)
- qml/* -> ~/.config/quickshell/ii/modules/ii/terminal/ ; term.py -> ~/.config/lalo-widgets/term.py
- Sustituye la pestaña Intelligence (IA, incluye Claude) de la barra lateral; se restaura al quitar
- Atajos: Ctrl+Shift+C/V copiar/pegar, Ctrl+Shift+T nueva, Ctrl+Shift+W cerrar, Shift+RePág/AvPág historial.
  Con la terminal enfocada, Esc va a la shell (la barra se cierra con Super+A o clic fuera)
- "Limpiar" borra solo la pestaña activa; confirmaciones con "No" por defecto
- vista_previa.py = simulación; prueba.py = motor + parches
- Barra lateral translúcida: parche en SidebarLeft.qml (sin sombra) y reglas de desenfoque; la ventana
  desacoplada (Ctrl+D) queda sólida. comun/fondo.py = fondo detallado para TODAS las vistas previas
- Requiere tmux. Memoria mientras la sesión siga iniciada (no sobrevive a reinicios)
- OJO: SidebarLeftContent.qml ya lo modifica el monitor de temperatura (pestaña Monitor); el parche
  solo cambia las expresiones de la IA. Verificar contra el archivo real antes de instalar

## Apariencia común
- comun/Cristal.qml (instalar en modules/ii/lalo/) guarda la transparencia de barra, widgets y barras
  laterales en ~/.config/lalo-widgets/cristal.json (el instalador debe crear esa carpeta).
  Desenfoque con ignore_alpha 0.05; sin sombras en barra flotante ni barras laterales
- Vistas previas: usar siempre comun/fondo.py (fondo detallado)

## 4. ajustes (SIN probar)
- qml/* -> ~/.config/quickshell/ii/modules/ii/ajustes/
- Globo "tune" en la barra horizontal; se abre con clic. Deslizadores: Todo, barra, widgets, izquierda, derecha
- Aquí van los ajustes futuros. La barra vertical no tiene los iconos de la colección

## Regla: lo que sale de la barra
Siempre como líquido pegado a la barra (comun/LiquidPopup.qml); en las vistas previas usar fondo.LIQUIDO

## Menús propios de end-4 en líquido (SIN probar)
- comun/LiquidDrop.qml -> modules/ii/lalo/
- StyledPopup.qml (reloj, batería, CPU/RAM, clima, bandeja oculta) se sustituye por barra/StyledPopup.qml;
  el original queda comentado. SysTrayMenu.qml (clic derecho en la bandeja) usa LiquidDrop, sin animación de cierre
- Las etiquetas de texto pequeñas (tooltips) no se cambiaron. Barra vertical: sin efecto líquido

## 5. sistema (motor probado con datos simulados; interfaz SIN probar)
- qml/* -> ~/.config/quickshell/ii/modules/ii/sistema/ ; sistema.py -> ~/.config/lalo-widgets/sistema.py
- Esquina inferior izquierda (6 px). IPC: qs -c ii ipc call barraSistema toggle
- Mismo tamaño que las barras laterales, una sola columna sin scroll: batería, CPU/RAM/temperaturas, discos (extraer uno o todos: solo USB/SD, nunca sistema,
  nunca forzado) y apps (4 recientes y luego 6 más usadas por tiempo en primer plano; apps.json local)
- CPU: modelo, hilos y frecuencia máxima; anillos de CPU, RAM y temperatura del paquete; carga media 1/5/15 min, carga por hilo,
  procesos e hilos totales, tiempo encendido; uso y GHz de cada hilo. "Más CPU ahora": 5 apps (agrupadas por nombre) con % de CPU,
  hilos y RAM
- Revisar al instalar: Config sidebar.cornerOpen.bottom debe ser false (si no, la esquina choca)

## 6. ventanas: clásicas / desplazables (probado con Hyprland SIMULADO)
- ventanas/lalo-ventanas.lua -> ~/.config/hypr/custom/lalo-ventanas.lua
- ventanas/ventanas.sh -> ~/.config/lalo-widgets/ventanas.sh
- Crear ~/.config/lalo-widgets/ventanas con "clasicas" (valor inicial)
- parches.ventanas añade una línea al final de custom/keybinds.lua
- ajustes/qml/VentanasState.qml y VentanasSeccion.qml -> modules/ii/ajustes/
- Botón en Ajustes + "?" con los atajos. Emergencia: Super+Ctrl+Alt+V
- Cambiar de modo hace "hyprctl reload": se pierden ajustes de Hyprland puestos solo en vivo
- Sin probar en Hyprland real: layout, mensajes colresize/move/swapcol y gestos

## 7. fotos: gestor + widget en el escritorio (probado en la nube con carpetas locales; Google SIN probar)
- fotos/qml/*.qml -> modules/ii/fotos/ ; fotos/fotos.py -> ~/.config/lalo-widgets/fotos.py
- parches.barra_fotos: icono en la barra (antes de la bandeja); parches.familia_fotos: widget en el escritorio
- Fuentes: carpetas locales (texto o selector del sistema: kdialog/zenity/yad), Google Drive con rclone
  (remoto `lalo-gdrive`, solo lectura, copia en ~/.cache/lalo-widgets/fotos/drive) y Google Fotos con el selector oficial
  (Photos Picker API; solo las fotos que Lalo elija). Google Fotos necesita credenciales propias:
  ~/.config/lalo-widgets/google-cliente.json (ID de cliente OAuth "App de escritorio"); el token queda en
  ~/.local/share/lalo-widgets/google-token.json (permiso 600). Nada de esto va en el repositorio.
- Ajustes en el panel de Ajustes (sección "Fotos"); configuración en ~/.config/lalo-widgets/fotos.json
- Paquete: rclone (sudo-al-final). Prueba: `python3 fotos/prueba.py` (servidor de Google simulado)

## 8. ola: onda pegada a la barra que se mueve con el audio (probada en la nube)
- ola/qml/*.qml -> modules/ii/ola/ ; ola/ola-cava.conf -> ~/.config/lalo-widgets/ola-cava.conf
- parches.familia_ola. Audio con cava (paquete en sudo-al-final). Color: el de la barra (tema), acento o blanco
- Ajustes en el panel de Ajustes (sección "Ola de la barra"): activa, solo con música, simétrica, altura, sensibilidad,
  suavidad, opacidad y color; se guardan en ~/.config/lalo-widgets/ola.json
- Las secciones de módulos se registran en comun/Secciones.qml; el panel de Ajustes se desplaza si no cabe

## 9. tareas: administrador de tareas (probado en la nube; necesita el módulo sistema)
- tareas/qml/*.qml -> modules/ii/tareas/ ; tareas/tareas.py -> ~/.config/lalo-widgets/tareas.py
- parches.lateral_tareas: pestaña "Tareas" en la barra izquierda junto a Terminal y Monitor de temperatura. Si las
  pestañas no caben, solo la activa muestra su nombre (antes el contenido se salía del área que recibe clics)
- Procesos: buscar, solo míos, ordenar por CPU/memoria/nombre, finalizar, forzar cierre (doble clic), prioridad baja,
  abrir ubicación, ejecutar nueva tarea. Sin sudo: los procesos de otros usuarios no se pueden cerrar
- Inicio: Hyprland propio (hypr/custom/execs.lua, se apaga comentando con «-- lalo-off »), Hyprland de end-4
  (protegido), autostart XDG (Hidden=true en ~/.config/autostart; se omite lo que no corre en Hyprland) y servicios
  de usuario (systemctl --user enable/disable; los esenciales protegidos). Se aplica al próximo inicio de sesión
- Prueba: `python3 tareas/prueba.py`
- Barra de sistema (6 dic 2026, a pedido de Lalo): ahora muestra lo que era Tareas → Rendimiento (batería, CPU con
  medidores, carga, temperaturas y uso por hilo, y discos), con desplazamiento si no cabe. Tareas queda con
  Procesos e Inicio. AppsView.qml ya no se usa (se conserva)

## 10. fondos (versión sencilla, sin estilo definitivo; probado en la nube, NO en la laptop)
- qml/* -> ~/.config/quickshell/ii/modules/ii/fondos/ ; fondos.py -> ~/.config/lalo-widgets/fondos.py
- parches.familia_fondos (carga FondosVentana) y parches.reglas_fondos (ventana "Fondos de pantalla" flotante y centrada)
- Abrir: lanzador «Fondos de pantalla» del menú de apps (~/.local/share/applications/lalo-fondos.desktop, lo crea
  el instalador y lo borra al quitar el módulo) o `qs -c ii ipc call fondos toggle`
- Internet: Wallhaven (sin cuenta, solo contenido apto, categorías general y anime, mínimo 1920x1080); vacío = más populares;
  al llegar al final carga la página siguiente. Mis fondos: ~/Imágenes/Wallpapers (la carpeta del selector de end-4)
- Vista previa con miniatura, resolución, peso y colores; Descargar (original) y Aplicar (descarga si hace falta y usa
  Wallpapers.apply de end-4, que regenera los colores del tema). Doble clic = aplicar
- Pendiente: estilo, fondos por hora/estación/clima, efectos interactivos

## 11. fondos-app: fondos animados e interactivos (app propia `qs -c lalo-fondos`; probado en la nube, NO en la laptop)
Lalo pidió solo fondos animados o interactivos (nada de imágenes fijas), de todas las fuentes posibles.
- `python3 fondos-app/empaquetar.py` -> `dist/lalo-fondos-instalador.sh` (instalar/actualizar/quitar, respaldo en
  ~/.config/lalo-widgets/respaldos/fondos-FECHA/, sin sudo). Instala ~/.config/quickshell/lalo-fondos/
  (*.qml, fondos.py, paleta.py, shaders/), el lanzador lalo-fondos-app.desktop y, si se acepta, en hypr/custom/ el arranque
  oculto al iniciar sesión (execs.lua), las reglas (rules.lua) y el atajo (keybinds.lua), líneas marcadas «-- lalo-fondos».
- Motor (shell.qml): capa Bottom en cada pantalla (detrás de las ventanas, encima del fondo y widgets de end-4) con
  video en bucle sin sonido (QtMultimedia) o shader (ShaderEffect). Estado en ~/.config/lalo-widgets/fondo-animado.json.
  Cerrar la ventana no detiene el fondo; sin fondo animado la app termina. Con LALO_FONDOS_OCULTO=1 arranca sin ventana.
- Arreglo (7 dic 2026), «tras reiniciar se queda estático»: el fondo de end-4 (`quickshell:background`) también está en la
  capa Bottom y el compositor pone encima la superficie más nueva. Al iniciar sesión end-4 y la app arrancan a la vez; si
  end-4 termina después, su fondo (un cuadro fijo del video, por switchwall) tapa al animado. Igual al reiniciar end-4,
  al bloquear/desbloquear o al reconectar la pantalla. Ahora la app «remonta» su capa (la oculta y la muestra: se crea de
  nuevo, encima) 1.5 s después de cada `openlayer>>quickshell:background` de Hyprland (lo avisa `fondos.py vigilar`), de
  cada cambio de pantallas y 4 s después de arrancar oculta. Probado en la nube con sway y eventos de Hyprland enviados
  a mano; sin probar en Hyprland real.
- Colores: 2.5 s después de aplicar captura un cuadro (~/.cache/lalo-fondos, guarda 3) y llama a switchwall.sh.
- Fuentes (fondos.py): MotionBGs (lee sus páginas; descarga 1080p de /dl/hd/ID; contenido de anime/juegos, uso personal),
  Wikimedia Commons (API, licencias libres, solo horizontales >= 720p, mejor webm <= 1080p). Videos en ~/Vídeos/Fondos animados.
  MoeWalls descartado: oculta la descarga con un código. Pixabay y Shadertoy: pendientes (necesitan cuenta y clave de Lalo).
- Shaders propios (fondos-app/shaders/*.frag -> .frag.qsb con qsb de qt6-shadertools; end-4 ya lo instala): Aurora, Fluido,
  Estrellas, Ondas. Usan los colores del tema y responden al ratón cuando está sobre el escritorio.
- Interfaz «Abanico» (9 dic 2026; diseño pedido por Lalo con dos capturas de referencia): `Abanico.qml`, capa Overlay a
  pantalla completa (espacio `lalo-fondos-abanico`, teclado exclusivo). Tarjetas en arco abajo; la elegida sube y muestra
  la paleta Material You que tendría el tema (PRIMARIO, SECUNDARIO, TERCIARIO, CONTENEDOR, SUPERFICIE con su hex);
  de fondo, el fondo elegido desenfocado con fundido; barra superior con pestañas (Mis fondos, Favoritos, MotionBGs,
  Wikimedia, Interactivos), búsqueda (filtro en las locales), ajustes, vistazo y cerrar; tira de colores con la posición;
  fila de atajos. Animaciones: entrada escalonada (760 ms), salida (300 ms), deslizamiento del arco (460 ms), fundido del
  fondo, panel de ajustes; «Animaciones completas» desactivado las acorta.
- Paletas: `paleta.py` (venv de end-4, materialyoucolor, mismo cálculo que `generate_colors_material.py`, respeta
  `appearance.palette.type`), miniaturas de videos con ffmpeg, caché en ~/.cache/lalo-fondos (paletas.json, miniaturas/).
  Los shaders usan los colores actuales del tema.
- Interfaz «Clásica»: la ventana de siempre, ahora con Favoritos, paleta en la vista previa y teclado. Se elige en
  Ajustes de la app (botón de ajustes, en las dos interfaces). Ajustes en ~/.config/lalo-widgets/fondos-app.json
  (interfaz, desenfoque, paletas, animaciones, favoritos).
- Atajos: **Super+Shift+W** abre o cierra la app (`abrir.sh alternar` → IPC `fondos toggle`; libre en end-4 21733c3 y
  en la colección; va en hypr/custom/keybinds.lua, por el instalador grande (marca «-- lalo») o el propio de la app
  (marca «-- lalo-fondos»); si ya está, el otro no lo repite). Dentro del abanico: ←/→ elegir, Inicio/Fin, RePág/AvPág
  (de 5 en 5), ↑/↓ o Tab cambiar de pestaña, Enter aplicar, Espacio vistazo, R al azar, F favorito, D descargar,
  / buscar, Esc cerrar; rueda y clic. En la clásica: flechas, Enter, F, D, /, Esc.
- Revisión de atajos (9 dic 2026): `botones` usaba Super+Alt+M, que end-4 ya usa para silenciar el micrófono: pasó a
  **Super+Alt+N**. No hay más choques entre la colección y end-4 21733c3.
- Pendiente: fondos según hora/estación/clima, Pixabay, Shadertoy, pausar con ventanas a pantalla completa.
- El módulo 10 (Wallhaven, imágenes) queda obsoleto; sigue en el instalador grande solo para poder quitarlo.

## 12. actualizador: actualiza el sistema cada 15 días (probado en la nube con pacman real; IA y servicio SIN probar)
- Archivos: `actualizador/qml/*.qml` → `quickshell/ii/modules/ii/actualizador/`; motor y servicio → `~/.config/lalo-widgets/actualizador/`;
  `sudo sh ~/.config/lalo-widgets/actualizador/instalar-sistema.sh` los pasa a `/usr/local/lib/lalo-actualizador/`,
  `/etc/systemd/system/lalo-actualizador@.service` + `.timer` y `/etc/polkit-1/rules.d/50-lalo-actualizador.rules`; instala
  `ollama` y baja el modelo `qwen2.5:1.5b` (~1 GB). Recomendado en modo optimizado. Quitar: `sudo sh /usr/local/lib/lalo-actualizador/quitar.sh`.
- Temporizador diario; solo actúa si pasaron 15 días (`/etc/lalo-actualizador.json`: `dias`, `solo_con_cargador`, `modelo`, `noticias`)
  y hay cargador. Pasos: base de datos de pacman aparte (no toca la real) → prueba en seco con `--print` → noticias de Arch desde la
  última actualización → reglas → IA local (Ollama, solo se enciende durante la revisión) → `snapper` (si existe) → `pacman -Syu --noconfirm`.
- Quedan fijos (`--ignore`, sin tocar `pacman.conf`): `hypr*`, `aquamarine`, `xdg-desktop-portal-hyprland`, `quickshell*`,
  `illogical-impulse-*`. Si llega un Qt nuevo, no actualiza nada y avisa (Quickshell necesita recompilarse con el instalador).
- Noticias: se descartan las de paquetes no instalados (título, luego nombres con guion del texto) y los avisos de seguridad
  «Update to X ≥ v to prevent…». Las demás pasan por las reglas (palabras clave) y por la IA, una pregunta por noticia:
  «¿pide pasos a mano?». La IA solo puede frenar, nunca saltarse una regla. Sin IA, deciden las reglas. Si no se pueden leer las
  noticias, no actualiza.
- Barra: icono junto a ajustes (punto rosa = listo; rojo = necesita revisión); panel líquido con estado, fechas, veredicto de la IA,
  paquetes, noticias y botones «Revisar» / «Actualizar ahora» (systemctl + polkit, sin contraseña para el grupo wheel). Notificación
  cuando se frena o termina. Estado: `/var/lib/lalo-actualizador/estado.json`; registro: `/var/log/lalo-actualizador.log`.
- No actualiza paquetes del AUR (Brave, Craft, Chrome): eso sigue con `paru`.

## 13. asistente: Luna, solo para la ZBook (probada en la nube; NO va todavía en el paquete)
- `luna.py` (servicio de usuario `lalo-luna`), panel en la barra superior (`BarLuna`, `LunaPanel`, `LunaAjustes`),
  Super+Alt+L. Oye «Oye Luna» (Vosk), transcribe con faster-whisper, piensa con Ollama (`qwen3:8b`, sin modo «pensar»)
  y habla con Piper. Apagar el micrófono apaga la voz.
- Rapidez (8 dic 2026): contexto 4096 (antes 8192: la caché ocupaba ~1.2 GB de los 4 GB de la Quadro), modelo cargado
  60 min, precalentado al arrancar y al oír «Oye Luna» (con la conversación real, así Ollama solo procesa el mensaje nuevo),
  instrucciones sin hora (la hora va como «[Ahora: …]» al inicio del mensaje: el prefijo no cambia y se reutiliza), habla cada
  frase en cuanto está completa, Whisper y la voz se cargan al arrancar (Whisper con la mitad de los hilos y haz 2) y la frase
  termina tras 0.75 s de silencio. En la nube (CPU de 4 núcleos): primera respuesta tras reiniciar de 26-44 s a 2.6 s.
- Entrenamiento: la prueba (PRUEBA=1) guarda en `salida-prueba`; si `salida` es de una prueba vieja, se aparta (no se borra).
- Botón de encendido en el panel (7 dic 2026): `energia.sh apagar` crea `~/.config/lalo-widgets/luna-apagada`, detiene y
  desactiva `lalo-luna` y `lalo-searxng` (no vuelven al reiniciar) y saca el modelo de la GPU (`ollama stop`); Ollama sigue
  encendido sin modelo. `encender` lo revierte. También como interruptor «Luna encendida» en sus Ajustes. `preparar.sh` no enciende a Luna si está apagada. En la nube: botón, marca
  y estado tras reiniciar end-4 probados; systemctl --user no (el contenedor no tiene systemd).
- Herramientas: buscar_paquete, buscar_web, leer_pagina, abrir, ejecutar. Ejecutar siempre pide permiso (botón o «sí» por
  voz); lo que necesita root usa `pkexec` (el diálogo de contraseña del sistema). La contraseña nunca se guarda.
- El historial guarda también las llamadas a herramientas y sus resultados (si solo guardara el texto, el modelo aprendía a
  decir «ya lo hice» sin hacerlo). Si aun así dice que hizo algo sin herramienta, se le avisa una vez; si insiste, Luna
  responde «No llegué a hacerlo» y lo inventado no se guarda.
- Búsqueda web: SearXNG local (`buscador.sh` lo instala sin sudo en `~/.local/share/lalo-widgets/luna/searxng`, commit
  `4101794`; servicio de usuario `lalo-searxng`, solo en 127.0.0.1:8888, sin cuentas ni claves). Si no está corriendo, Luna
  prueba DuckDuckGo y Wikipedia. Ollama y SearXNG se llaman sin proxy (son locales).
- Instalador de prueba: `python3 empaquetar.py --luna` → `dist/lalo-luna-prueba.sh`. Se copia a
  `~/.local/share/lalo-widgets/luna-prueba` (no reemplaza el grande ni su lanzador) y corre `instalar.py --solo asistente`.
  El instalador grande, que no trae Luna, la conserva si ya está instalada (parches y archivos intactos).
- Voz: `entrenar-voz.sh` entrena la voz de Marlene en la GPU (8 a 12 h; se puede cortar y continuar). En piper1-gpl
  `71d01e8` se apaga UTMOS y se quita el guardado por `val_mos`: si UTMOS no carga, ese guardado detenía el entrenamiento.

## 14. pozolphone: el celular (Honor 400) en la laptop (probado en la nube con KDE Connect real y un celular simulado)
- Base: KDE Connect (`kdeconnectd`) por D-Bus con `busctl` (sin dependencias de Python). Servicio de usuario
  `lalo-pozolphone` → `~/.config/lalo-widgets/pozolphone/pozolphone.py servicio`; socket `$XDG_RUNTIME_DIR/pozolphone.sock`
  (JSON por línea). Ajustes en `~/.config/lalo-widgets/pozolphone.json`; datos en `~/.local/share/lalo-widgets/pozolphone/`.
- **Globo en la barra** (`BarPozol`, antes de CPU/memoria, cerca del centro): al pasar el mouse gotea el desplegable líquido
  (`PozolPanel`): batería y señal, llamada entrante, música del celular, pestañas Avisos (responder y descartar),
  Portapapeles y Mensajes; botones hacer sonar, enviar archivos y abrir la app. Clic lo deja abierto. Arrastrar archivos al
  globo los manda al celular. Punto de color = hay notificaciones. Super+Alt+V abre el portapapeles.
- **Portapapeles**: historial propio con origen (laptop/celular), búsqueda, fijar, borrar, imágenes, mandar al celular.
  Laptop → celular: automático (KDE Connect). Celular → laptop: un toque en el celular (límite de Android). Lo que llega del
  celular se reconoce por sus tipos (solo `text/plain`) y la actividad de `kdeconnectd`. Nunca guarda lo copiado de gestores
  de contraseñas (`x-kde-passwordManagerHint`). Límite y caducidad en Ajustes → PozolPhone.
- **App** (`qs -c pozolphone`, menú de apps «PozolPhone», `abrir.sh [hilo N]`): Mensajes SMS (conversaciones, responder,
  nuevo), Fotos recientes (cámara y capturas; arrastrar al escritorio; la captura nueva aparece sola), Archivos del
  celular (SFTP de KDE Connect; guardar en Descargas), Portapapeles, Pantalla (scrcpy por depuración inalámbrica:
  emparejar y conectar desde la app) y Panel y monitor (QR, segunda pantalla).
- **Página Panel** (celular como monitor táctil): `http://IP-DE-LA-LAPTOP:8766`, solo red local; el QR lleva un código
  que se guarda en una cookie (sin él responde 403; «Nuevo código» invalida el anterior). CPU, temperatura, RAM, GPU
  NVIDIA (solo si ya está despierta), uso por hilo, red, batería, ventiladores, temperaturas, procesos y tabla de los
  últimos minutos; botones (música, volumen, brillo, bloquear, modo de ventanas, fondos, Luna) de una lista fija, sin
  shell; portapapeles (tocar copia, pegar y enviar a la laptop). Colores del tema de end-4. Mide solo mientras la página
  está abierta.
- **Segunda pantalla**: salida virtual de Hyprland (`hyprctl output create headless`) + `wayvnc` con usuario, contraseña
  y TLS en el puerto 5901; en el celular, la app AVNC.
- **Llamadas**: pausa la música de la laptop (no la del celular) y Luna dice quién llama. KDE Connect no avisa al colgar:
  el aviso caduca a los 45 s.
- **Luna** (fase 5): herramientas `celular_estado`, `celular_mensajes`, `celular_responder` (pide permiso, como
  «ejecutar»), `celular_sonar`, `celular_enviar`; solo si PozolPhone está corriendo.
- Fase 6 (webcam, notificaciones de la laptop en el celular, touchpad, bloqueo por proximidad, llamadas): no se hizo.
- Lalo, en el Honor: instalar KDE Connect (Play Store); Ajustes → Aplicaciones → Inicio de aplicaciones → KDE Connect:
  manual, con inicio automático, secundario y en segundo plano; Batería → sin restricciones; dar permisos de
  notificaciones, SMS, contactos, teléfono y archivos. Para la pantalla: opciones de desarrollador → depuración USB e
  inalámbrica. Emparejar con la laptop en la misma Wi-Fi.
- **Sin probar** (no hay celular real en la nube): el Honor real, fotos y archivos por SFTP, scrcpy, la segunda pantalla
  (Hyprland + wayvnc + AVNC), el firewall (ufw), el servicio de usuario con systemd y la página en un celular de verdad.

## 15. spotify: fila, playlists y búsqueda junto al icono de música (probado en la nube con un Spotify simulado)
- Icono redondo (`BarSpotify`, «queue_music») justo antes del Media de end-4. Al pasar el mouse gotea el desplegable
  líquido (`SpotifyPanel`, tamaño fijo 420×600); clic lo deja abierto; Super+Alt+P (Super+Alt+S ya lo usa end-4).
- Arriba, siempre, una fila del mismo alto que las canciones: portada (mismo tamaño), indicador de que suena (ondas;
  en pausa, un círculo de pausa), nombre, barra de avance debajo del nombre (clic para saltar), «me gusta» (corazón),
  aleatorio y atrás / pausa / adelante. Sin repetir ni portada grande: el reproductor de end-4 está justo al lado.
  Aleatorio: apagado → encendido (punto debajo). El **aleatorio inteligente** se muestra (✦), pero Spotify no deja
  encenderlo ni apagarlo por la API: solo desde su app.
  Abajo, **una sola vista a la vez**, así el tamaño no cambia:
  - **Fila**: lo que sigue; tocar una canción salta hasta ella.
  - **Playlists**: crear, abrir, reproducir; «Tus me gusta» (canciones guardadas) aparece primero, de solo lectura.
  - **Buscar**: canciones y playlists (escribe y espera medio segundo).
  - Menú ⋮ de cada canción: reproducir ahora, agregar a la fila, agregar a una playlist propia, quitar de la playlist
    abierta, guardar o quitar de «Tus me gusta». Los menús tapan la vista; no crecen.
- El módulo también ensancha el reproductor de la barra de end-4 (el nombre de la canción): Ajustes → Spotify →
  «Ancho del reproductor de la barra», deslizador de +0 a +320 px (120 por omisión; vista previa en vivo, se guarda al
  soltar en `spotify.json`, `ancho_reproductor`). Los espacios de trabajo se recorren la mitad. Se deshace al quitar el módulo.
- «Me gusta»: `PUT/DELETE /me/library?uris=` (API de 2026), con respaldo a `/me/tracks?ids=`; permiso `user-library-modify`.
- Sincronía: lee la app de Spotify abierta (o en segundo plano) por MPRIS y la API web; se refresca cada 6 s solo mientras
  el desplegable está abierto y al cambiar de canción. Si no hay dónde reproducir, abre Spotify y le pasa la reproducción.
- Fila, playlists y búsqueda no existen en MPRIS: usan la **API web de Spotify** con permiso OAuth (PKCE: sin contraseña
  ni secreto guardado). `~/.config/lalo-widgets/spotify.py` (órdenes en su ayuda), Client ID en
  `~/.config/lalo-widgets/spotify.json`, sesión en `~/.local/share/lalo-widgets/spotify/token.json` (0600).
- **Lalo, una sola vez**: al instalar el módulo se abre `~/.config/lalo-widgets/spotify-LEEME.html` (también en Ajustes →
  Spotify → «Ver instrucciones») con el enlace y los pasos: developer.spotify.com/dashboard → Create app → Redirect URI
  `http://127.0.0.1:8767/callback` → Web API → copiar el Client ID → Ajustes → Spotify → Conectar. Los pasos en la web se
  pueden hacer desde el celular (el Client ID se pasa a la laptop con el portapapeles de PozolPhone); conectar, en la laptop.
  Solo se abre si aún no hay sesión.
- **Premium**: desde febrero de 2026 Spotify exige Premium al dueño de una app en modo desarrollo (máximo 5 usuarios). Sin
  Premium la API no responde: el desplegable solo muestra lo que suena con atrás / pausa / adelante (MPRIS).
- **Sin probar** (en la nube no hay cuenta de Spotify): la API real (OAuth, Premium, nombres de 2026 `/items`, con
  respaldo a `/tracks`), la app de Spotify real y los emojis en nombres (el contenedor no tiene fuente de emoji).

### App «Música» (parte del módulo spotify; probada en la nube con búsquedas reales, SIN audio ni video de YouTube)
- App aparte a pantalla completa: `qs -c lalo-musica` (`~/.config/quickshell/lalo-musica/shell.qml`). Se abre desde el menú
  de apps («Música»), con el botón ⤢ del desplegable de Spotify o con `sh ~/.config/lalo-widgets/abrir-musica.sh`
  (`abrir-musica.sh buscar TEXTO` abre buscando). Teclas: espacio pausa, `/` o Ctrl+F busca, Esc cierra resultados.
- Diseño: detrás, el **video oficial** de la canción (mudo, sigue la posición de la canción ±1.2 s y su pausa); si no hay
  video oficial, la portada grande desenfocada con un zoom lento. Reloj grande arriba, fila y playlists en vidrio a la
  izquierda, letras sincronizadas al centro (LRCLIB) y una barra flotante abajo: origen, buscar, atrás/pausa/adelante,
  canción con avance, me gusta (Spotify), volumen y botones para apagar el video o las letras (`musica.json`).
- **Carátulas de la lista**: al sonar una lista (playlist, radio de YouTube Music o la fila de Spotify) salen las carátulas
  una tras otra en un carrusel 3D abajo al centro: la que suena al centro (marco del color del tema y «Sonando»), las de
  antes a la izquierda y las que siguen a la derecha, giradas hacia el centro y juntas (se enciman un poco). Al cambiar de canción se desliza solo. Rueda
  o arrastre para ver la lista (vuelve sola a la que suena a los 5 s); clic en una de un lado la trae al centro y clic en
  la del centro (o doble clic) la reproduce. En Spotify solo se puede saltar hacia adelante. Con carrusel, las letras
  muestran solo la línea actual, arriba de él. Botón ▥ en la barra para ocultarlo (`musica.json`, `caratulas`).
- **Buscar** en «Automático» (los cuatro a la vez) o en uno: Spotify (API web, la del desplegable), YouTube Music
  (`ytmusicapi`), YouTube y SoundCloud (`yt-dlp`). SoundCloud marca «30 s» en canciones de disquera (solo da el avance).
- **Sonar**: Spotify en su app (oculta, como el desplegable). YouTube Music, YouTube y SoundCloud en un `mpv` sin ventana
  (`musica.py`; socket `$XDG_RUNTIME_DIR/lalo-musica-mpv.sock`, MPRIS con `mpv-mpris`). Al elegir de YouTube Music se arma
  una radio de 25 canciones (la fila de la izquierda). Al cambiar de origen se pausa el otro. Pasa por PipeWire: el
  ecualizador y la ola funcionan igual.
- **Video oficial**: `musica.py video ARTISTA TÍTULO` busca en YouTube Music videos del mismo canal del artista con el
  título de la canción; prefiere los marcados «video oficial» (OMV) y descarta letras, covers, en vivo, instrumentales,
  remix y «official audio». Si nada pasa, queda la portada. Se guarda cuál es (`~/.cache/lalo-widgets/musica/videos.json`,
  hasta 500; «sin video» se reintenta cada semana); el enlace directo caduca en horas y se pide de nuevo. En modo
  optimizado el video baja a 480p y los paneles van sin desenfoque en vivo.
- Dependencias: `mpv mpv-mpris deno qt6-multimedia-ffmpeg` (sudo; YouTube exige deno a yt-dlp) y un entorno de Python
  propio con `ytmusicapi` y `yt-dlp` en `~/.local/share/lalo-widgets/musica/venv` (lo crea el instalador, sin sudo;
  `musica.py actualizar` los pone al día cuando YouTube cambie algo).
- **Sin probar**: el audio y el video de YouTube y SoundCloud (en la nube YouTube pide «confirma que no eres un robot» y
  los servidores de video no están permitidos): en la nube el video de fondo se probó con un video local en su lugar.
  Spotify real (sin cuenta en la nube). Rendimiento del video 1080p en la ZBook y 480p en la ASUS.

## 16. mascota: Axo, el ajolote que cuelga de la barra (probado en la nube con sway; seguir el mouse SIN probar)
- Archivos: `mascota/qml/` → `quickshell/ii/modules/ii/mascota/`, `mascota/mascota.py` → `~/.config/lalo-widgets/mascota.py`.
  Parche: `PanelLoader { component: Mascota {} }` en `IllogicalImpulseFamily.qml`. Sin paquetes nuevos ni sudo.
- Cuelga de un hilo (cadenita, hilo o sin hilo) bajo el centro de la barra; se columpia con física de péndulo (se puede
  arrastrar) y se mece solo de vez en cuando (no en modo optimizado). Al pasar el mouse (o con clic, que lo deja abierto)
  su panel gotea desde la barra (`comun/LiquidPopup.qml`) y el ajolote se sube a él. Doble clic: se enamora; muchos
  clics seguidos: se enoja; columpiarlo fuerte: se marea. Se oculta con ventanas a pantalla completa y con la pantalla
  bloqueada.
- **Se asoma a chismosear** (`MascotaAsomo.qml`): a veces, en vez de colgar, se sube y asoma solo la cabeza por la izquierda, la derecha o abajo,
  encima de las ventanas, de una a tres veces, y vuelve a colgarse. Con un clic se asusta. Estilo → «Asomarse a chismosear»: Nunca, Poco (15-30 min),
  Normal (5-12) o Mucho (1-3). No sale en foco, dormida ni con ventanas a pantalla completa. Verla ya: `qs -c ii ipc call mascotapanel asomar`.
- Pestañas: **Hoy** (foco rápido y resumen), **Foco** (25/40/50/90 min, descansos, pausa y cortar; el tiempo se ve bajo
  el ajolote), **Pendientes** (y recordatorios), **Rachas** (hábitos con meta diaria, hora de aviso, racha y semana),
  **Orden** (acomoda los archivos sueltos de Descargas en «Ordenado por Axo/tipo»; nunca borra, «Deshacer» los
  regresa; no toca carpetas ni descargas a medias ni archivos de menos de 2 min) y **Estilo**.
- Se le escribe en español: «recuérdame pagar la luz mañana a las 9», «… en 20 minutos», «… todos los días a las 11»,
  «foco de 40 en la tesis», «8 vasos de agua», «tengo que llamar al contador». Lo que no entiende se lo pasa a Luna si
  está prendida (la ZBook); si no, lo anota como pendiente. El micrófono solo aparece con Luna (no repite la voz).
- Avisos: notificaciones de end-4 (`notify-send`) y un globo junto al ajolote. Datos en
  `~/.local/share/lalo-widgets/mascota/datos.json`; ajustes en `~/.config/lalo-widgets/mascota.json`.
- **Personaje** (22 dic 2026): en Estilo se elige arañita (de fábrica, «Teji») o ajolote («Axo») con una tarjeta por
  personaje; cada uno guarda su nombre y sus ojos. Cuerpos en `CuerpoArana.qml` y `CuerpoAjolote.qml`; la cara, los ánimos y
  los accesorios siguen en `Ajolote.qml`. La arañita baja en hilo de seda y a veces trepa.
- Estilo (pestaña y sección «Mascota (arañita o ajolote)» de Ajustes): personaje, nombre, color «Tema» (sigue el color de end-4 en vivo) o
  variedades (leucístico, rosa, dorado, lavanda, menta, melánico, propio con tono de cuerpo y branquias), ojos pixel /
  redondos / brillantes, contorno, tamaño, hilo y largo, y qué le afecta (música, temperatura y batería, notificaciones,
  festividades y antojos, dormir de 1 a 6 am).
- Reacciones: audífonos y baile con música; banda en foco; sudor ≥ 88 °C; cansado con batería baja; dormido de 1 a 6;
  sorpresa con cada notificación (también las de PozolPhone). México: café de olla (7-10), taco (13:30-15), chela el
  viernes desde las 18, calaverita (31 oct-2 nov), sombrero (15-16 sep), gorro navideño (diciembre a Reyes).
- IPC: `qs -c ii ipc call mascota decir "…"` / `festejar`; `qs -c ii ipc call mascotapanel toggle`.
- **Casa** (23 dic 2026; `MascotaCasa.qml`, `MascotaJuego.qml`, `FondoCasa.qml`, `Dibujo.qml`): primera pestaña del panel. Pecera o rincón con telaraña.
  - *Cuidados*: comida, energía y cariño bajan despacio y nunca de 10; la mascota no se muere ni se va. Con menos de 25 se pone triste.
  - *Comer*: arrastrarle a la boca (o tocar) taco, elote, pan de muerto, concha, tamal, paleta o jamaica; cada personaje tiene favoritos. La comida se
    gana: regalo diario, pendientes, focos, hábitos y juegos. *Bañar* (tallar con el mouse), *Dormir* (apaga la luz y recupera energía).
  - *Tocarla*: ojo, cabeza, lados, panza (cosquillas) y patas reaccionan distinto; pasarle el mouse apretado es acariciar.
  - *Repíteme*: oye por el micrófono y lo repite más agudo. Solo con el botón; no se guarda nada (`parec` y `pacat`, de `libpulse`).
  - *Jugar*: «Atrapar comida» y «Columpio», 30 segundos. *Adornar*: 12 adornos que se desbloquean con el uso.
  - *Personalidad*: tranquila, dormilona, chismosa, juguetona o gruñona, según cómo se le trate en los últimos días.
- **La misma en el celular**: Estilo → «La misma en el celular» (apagado de fábrica) muestra un código; se escribe una vez en la Capa. En la misma wifi se junta
  la vida de la mascota (cuidados, comida, casa, récords y personalidad); **no** pendientes, recordatorios ni hábitos. Puerto **1763** TCP y UDP, mensajes
  firmados con el código (sin cifrar), nada sale de la red local. Si hay cortafuegos y no se abrió para PozolPhone:
  `sudo ufw allow 1714:1764/udp; and sudo ufw allow 1714:1764/tcp`
- Reglas y datos: `mascota/mascota_vida.py` (gemelo de `Vida.kt`), `vida.json` y `enlace.json` junto a `datos.json`. Comidas y adornos se dibujan
  **una sola vez** en `mascota/compartido/mascota-catalogo.json` y los usan Linux y Android. Prueba: `python3 mascota/prueba.py` (casos en `prueba-vida.json`, los
  mismos que corre `VidaTest.kt`).
- **Sin probar**: que siga el mouse con la mirada fuera de su panel (lee la posición del cursor por el socket de
  Hyprland; en la nube no hay Hyprland: ahí mira a su alrededor al azar), la batería real (UPower) y la temperatura real.

## En espera (no programar hasta que Lalo lo pida)
- Barras de espectro en el borde inferior del escritorio, como en la captura del menú multimedia

### Fondos: vistas previas en movimiento (9 dic 2026)
En el Abanico, la tarjeta del centro reproduce su video (sin sonido) al detenerse; en la cuadrícula clásica, la
miniatura se mueve con el ratón encima o al elegirla. Los shaders ya eran miniaturas vivas. Solo un video a la vez
(dos con ratón y elegida en la clásica) para no cargar el decodificador.

## 16b. Dock de abajo (end-4)
Ajustes → «Dock de abajo»: **Fijo** · **Se asoma** · **Oculto** (`ajustes/qml/DockSeccion.qml`; solo cambia `dock` en el `config.json` de end-4, que en Linux
sigue como esté). En Windows se enciende solo la primera vez, con las apps ancladas en su barra (`windows/LEEME.md`). Probado en end-4 real con sway y en
Windows de GitHub; sin probar en Hyprland. En Android ya existe el dock del inicio: no aplica.

## 17. lateral: dock de herramientas en la orilla derecha (probado en la nube con sway; Hyprland y laptop SIN probar)
- Archivos: `lateral/qml/` → `quickshell/ii/modules/ii/lateral/`. Parche: `PanelLoader { component: Lateral {} }` en
  `IllogicalImpulseFamily.qml`. Necesita Apariencia y Sistema. Sin paquetes nuevos ni sudo.
- Anillos con icono y porcentaje; al pasar el mouse (o con clic) sale una lengua líquida con el detalle; la chincheta la deja
  abierta. La rueda del mouse sobre Volumen o Brillo los cambia.
- Engrane de abajo (o Ajustes → «Dock de la derecha»): elegir hasta 7 herramientas, ordenarlas arrastrando y modo: **Se asoma**
  (a la vista con el escritorio libre; con ventanas se esconde y sale al llevar el mouse a la orilla), **Fijo** (aparta su espacio) u **Oculto**.
- Herramientas: procesador, memoria, batería, espacio, volumen, brillo, foco, pendientes, música, red, ventanas (lista de las abiertas, la
  última usada primero: clic para ir, la cruz o clic de en medio la cierra, «Ver todas» abre la vista general de end-4), captura, bloquear, apagar o salir. Foco y pendientes solo salen con la mascota instalada; batería, si la hay.
- Se guarda en `~/.config/lalo-widgets/lateral.json`. IPC: `qs -c ii ipc call lateral abrir ram` / `ajustes` / `cerrar`.

## Interfaz «tablero» y física de la mascota (22 dic 2026)
- `comun/Ficha.qml`, `Linea.qml`, `Palitos.qml`, `MedioAnillo.qml`: tarjeta con cifra y su gráfica. Los usan Sistema y el dock.
  `Cristal.suave`: texto secundario que se lee sobre el vidrio.
- Sistema: procesador, memoria, temperatura e hilos en cuatro tarjetas; clic en «Hilos» abre el detalle de cada uno.
- `mascota/qml/Cuerda.qml`: hilo elástico que se afloja y se curva, cuerpo con su propia inercia, branquias, patas y cola que
  llegan tarde. Se puede jalar hacia cualquier lado y lanzar. Es la misma física que `android/…/Cuerda.kt` (con pruebas).

## 18. windows: la misma interfaz en Windows 10/11 (probada en un Windows Server 2025 de GitHub, NO en los equipos de Lalo)
`windows/`: los mismos QML de end-4 y la colección sobre una capa que imita a Quickshell (PySide6). Botones en Ajustes → Ventanas para el tipo de
ventanas (normales, mosaico, columnas) y los atajos (Windows o Linux). Se instala y se quita sin administrador. Ver `windows/LEEME.md`.

## 20. seguridad: las herramientas que trae Kali, instaladas directo en cada sistema
Ajustes → **Seguridad**: nueve categorías; se eligen todas, una categoría o una por una. **Sin Kali, contenedor ni máquina virtual** (así lo pidió Lalo). Va con
`apariencia`, así llega a todos al actualizar. Unos 2 minutos después de la primera actualización se abre **una sola vez** una terminal con el menú; Enter = no.

- **Catálogo** (`seguridad/catalogo.json`, el mismo para los tres): sale de cruzar la lista oficial de Kali (`kali-meta`) con lo que existe en cada sistema.
  Los nombres son los de Kali. `sin_paquete` = las 115 que no existen para Arch ni BlackArch, o vienen rotas (se dejaron fuera; se instalan a mano desde su página).
- **Linux:** 476 con `pacman`: 113 de los repositorios normales y 363 de **BlackArch**, que se agrega solo con permiso, con su instalador oficial (fijado a una versión y con
  huella comprobada; él comprueba la firma de su llavero). Antes actualiza el sistema (`pacman -Syu`), porque Arch no admite instalar sin estar al día. Muestra lo que
  baja y ocupa (todas: 12 y 31 GB), deja 5 GB libres y pregunta. Si una falla o choca con algo tuyo, la deja fuera y sigue. La contraseña la escribe Lalo.
- **Windows:** 47 con winget o Scoop; las demás no tienen versión para Windows en esos catálogos. Sin WSL. Defender puede borrar varias; no se le ponen excepciones.
- **Android:** 39 paquetes de Termux y `sqlmap`, sin root: se copia el comando (ver `android/LEEME.md`).
- **Quitar:** solo las que se instalaron desde aquí. Quitar la colección no las quita: hacerlo antes desde Ajustes. BlackArch se queda en `/etc/pacman.conf`.
- Quien instaló el Kali aparte de la versión 2026-12-29 (solo estuvo en el enlace directo) ve un botón para quitarlo; nunca se borra solo.
- Usarlas solo en equipos y redes propios o con permiso.
- Pruebas: `python3 seguridad/prueba.py` (programas simulados) y `.github/workflows/seguridad.yml` (Arch, Windows y Termux reales: instala, usa y quita unas cuantas y
  comprueba todos los nombres).

## 19. novedades: actualizaciones de la colección (Linux, Windows y Android)
Ajustes → **Actualizaciones**: «Buscar ahora», «Instalar» y «Volver a la versión anterior». De fábrica está en *A mano* (así lo pidió Lalo): no se conecta
hasta que se pulsa. También hay *Avisar* y *Automáticas*. Va con el módulo `apariencia`.

- **Qué llega:** solo lo que se publica con `publicar.py`, que arma `dist/novedades.json` (números de versión, direcciones fijadas a un commit, SHA-256 y notas)
  y lo firma con la llave del APK. Cada equipo comprueba firma, huella y que el número sea mayor.
- **Cuándo:** a mano, al pulsar. En los otros dos modos revisa cada 6 horas; en *Automáticas* se instala solo sin bloqueo, pantalla completa ni música (Linux y Windows); en Android, con wifi y la pantalla apagada.
- **Linux** (`novedades.py` + `instalar.py --actualizar`): solo pone al día los módulos ya instalados. No escribe nada si un parche no aplica, si cambiaste un archivo a
  mano o si un `.py` trae un error. Respalda, copia, pide a Quickshell recargar y busca errores: si no carga, restaura (y si la interfaz se cerró, la abre). Si se
  apaga a la mitad, restaura al volver. Los paquetes nuevos se muestran como comando `sudo`; nunca se ejecutan.
- **Windows** (`instalador.ps1`, acciones `actualizar` y `volver`): guarda `programa.anterior`; si la nueva no contesta en 90 s, regresa sola. Si cambian los paquetes de
  Python, no se instala sola: espera a que pulses «Instalar».
- **Android** (`Novedades.kt`, proceso aparte `:novedades`): Android no permite volver a una versión anterior; un problema se arregla publicando otra.
- Una versión que falló, o de la que te regresaste, no se vuelve a instalar sola.
