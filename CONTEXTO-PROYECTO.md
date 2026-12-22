# Contexto completo del proyecto «Colección de widgets de Lalo» (para continuar en otro chat)

> Documento de traspaso, al 9 de diciembre de 2026. Súbelo a un chat nuevo y di: «Lee este archivo completo antes de
> hacer nada; continúa el proyecto con estas reglas». Complementa (no reemplaza) a `CLAUDE.md`, `LEEME.md` y
> `PRUEBAS-NUBE.md` del repositorio, que tienen el detalle de cada módulo y de cada prueba.

---

## 1. Qué es el proyecto

Una colección de widgets, apps y ajustes propios para el escritorio de Lalo, montada **sobre end-4 / illogical-impulse**
(dotfiles de Hyprland con **Quickshell**, `~/.config/quickshell/ii`). Se instala con un instalador propio (un solo
archivo `.sh`) que copia módulos y aplica **parches mínimos y reversibles** sobre archivos de end-4.

- Repositorio (privado): `LaloPalooza/widgets-linux` — https://github.com/LaloPalooza/widgets-linux
- **Rama de trabajo actual: `lalo/ligera`** (la que instala Lalo). Árbol: https://github.com/LaloPalooza/widgets-linux/tree/lalo/ligera
- La sesión en la nube desarrolla en una rama propia (`ccr-…`) y **empuja a `lalo/ligera`** (`git push origin HEAD:lalo/ligera`).
- Idioma de todo (código, comentarios, interfaz, commits, documentación): **español**.

## 2. Equipos de Lalo

| | Laptop principal («modo normal») | Laptop secundaria («modo optimizado») |
|---|---|---|
| Modelo | HP ZBook 15 G6 (host `POZOLEBOOKL`) | ASUS F556UA |
| CPU / GPU | i7-9850H, 64 GB, NVIDIA Quadro T1000 (4 GB) | i5-6200U, Intel HD 520 |
| Sistema | CachyOS, Hyprland 0.57.2 (configuración **Lua**), Quickshell 0.3.2 | CachyOS, igual |
| Escritorio | end-4 / illogical-impulse commit `21733c3` | igual |
| Shell | **fish** (los comandos que se le den deben funcionar en fish: nada de `<<EOF`) | fish |
| Usuario | `eduardoo`, pantalla `eDP-1` | — |
| Otros | `qt6-multimedia-ffmpeg` instalado; SSD de 512 GB con Windows (**no se toca**); `/mnt/compartido` = disco NTFS compartido (no se toca) | — |

Celular: **Honor 400** (Android), conectado con KDE Connect (módulo PozolPhone).

## 3. Reglas de trabajo (obligatorias; vienen de `CLAUDE.md` y de cómo hemos trabajado)

1. Responder en **español**, directo, conciso y técnico. Lalo escribe a veces en mayúsculas y con erratas: no es enojo.
2. Si Lalo dice «solo responde» o «no hagas nada»: no cambiar nada.
3. **Antes de borrar o sobrescribir algo, preguntar (por defecto «No»).** Después de las pruebas, dejar todo como estaba.
4. **Avisar siempre lo que no se pudo probar.** Nunca decir «funciona» de algo que no se ejecutó de verdad.
5. **Nada de simulaciones ni maquetas HTML** como prueba: solo capturas del programa corriendo de verdad.
6. **No escribir contraseñas ni ejecutar `sudo`**: se le da el comando a Lalo y él lo ejecuta. Los comandos sudo pendientes
   viven en `sudo-al-final.txt`; se le da solo la línea del módulo en turno.
7. Cambios propios de Hyprland **solo** en `~/.config/hypr/custom/` (rules.lua, keybinds.lua, execs.lua), marcados con `-- lalo`.
8. **Después de cada cambio que quede bien** (esto es lo más importante del flujo):
   1. `python3 empaquetar.py` → regenera `dist/lalo-widgets-instalador.sh` (y `python3 fondos-app/empaquetar.py` si cambió la app de fondos; `python3 empaquetar.py --luna` para Luna).
   2. Commit y `git push origin HEAD:lalo/ligera`.
   3. Darle a Lalo **el link del commit** y **los dos comandos de instalación** (vale para los dos modos):
      ```
      curl -fL -o ~/Descargas/lalo-widgets-instalador.sh https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-widgets-instalador.sh
      sh ~/Descargas/lalo-widgets-instalador.sh
      ```
   4. Si el cambio toca un servicio de usuario, añadir el `systemctl --user restart …` correspondiente.
9. Cada módulo nuevo va en `MODOS` de `instalar.py` **en ambos modos** (salvo que Lalo diga otra cosa) y debe verse bien en
   los dos (vidrio vía `comun/LiquidPopup.qml` / `comun/Modo.qml`).
10. Anotar en `LEEME.md` cada corrección y lo que quede sin probar; en `PRUEBAS-NUBE.md` qué se ejecutó, qué falló y qué se corrigió.
11. Commits: mensaje en español; **nunca** poner identificadores de modelo de IA en commits, código ni documentos del repo.
    Terminar el mensaje con las líneas de atribución que indique la sesión (Co-Authored-By / Claude-Session).
12. **No crear pull requests** salvo que Lalo lo pida. No comentar en GitHub salvo que lo pida.
13. Secretos (claves, tokens): nunca en el chat ni en el repo. Spotify usa PKCE (el «client secret» nunca se pide).
14. Datos personales de Lalo (correo, etc.): privados; no mandarlos a servicios externos.
15. Lalo tiene uso limitado del chat: cuando pide varias cosas, hacerlas **una por una, empujar cada una y dar el link**
    en cuanto esté, en el orden de prioridad que él da.
16. Al mencionar a cualquier persona cuyo pronombre no se conoce, usar formas neutras.

## 4. Reglas de diseño y estética

- **Colores del tema de end-4** (`Appearance.colors…`, `Appearance.m3colors…`), que cambian en vivo con el fondo (matugen).
  Nada de colores fijos (salvo negro/blanco translúcido sobre imágenes).
- **Lo que sale de la barra es «líquido»**: popups pegados a la barra que «gotean» (`comun/LiquidPopup.qml`), con vidrio.
- **Misma transparencia en todo**, controlada desde el panel de **Ajustes** (botón en la barra). Ahí van todos los ajustes:
  cada módulo nuevo agrega una **sección plegable** registrada en `comun/Secciones.qml`.
- Cerrar popups al hacer clic fuera (`cerrarFuera` + `HyprlandFocusGrab`; singleton `comun/Globos.qml`: abrir uno cierra el otro).
- **Anulado: no hay widgets propios en el escritorio** (`*DesktopWidget.qml` se conservan pero no se instalan).
  **Excepción autorizada:** el widget de fotos (`fotos/`, base `comun/DesktopWidget.qml`). Los widgets de end-4 no se tocan.
- Estilo Material 3 de end-4: píldoras, esquinas redondeadas, `MaterialSymbol` para iconos, `StyledText`, `RippleButton`, `StyledSwitch`.
- Modo optimizado = estética «girly» rosa (módulo `rosa`, iconos Papirus con carpetas rosas) y **vidrio prerenderizado**
  (imagen desenfocada fija en vez de desenfoque en vivo).
- Animaciones suaves pero baratas; en modo optimizado se bajan refrescos (ver §7).

## 5. Filosofía técnica

- **Parches mínimos y reversibles** sobre end-4 (`parches.py`): cada archivo se recalcula desde su versión limpia
  (`quitar()`) con los módulos instalados; marca `// lalo` / `-- lalo`. Quitar un módulo conserva los demás y la pestaña
  propia de Lalo «Monitor de temperatura» de `sidebarLeft/SidebarLeftContent.qml`.
- **Respaldo antes de escribir** (`~/.config/lalo-widgets/respaldos/FECHA/`), preguntas con «No» por defecto, no cierra programas.
- Lógica en **Python** (scripts `~/.config/lalo-widgets/*.py`, JSON por línea hacia QML) y vista en **QML** (Quickshell).
  Servicios largos como **servicios de usuario systemd** (`lalo-eq`, `lalo-pozolphone`, `lalo-luna`, `lalo-searxng`…).
- **Sin cortes ni sorpresas**: p. ej. el ecualizador nunca cambia la ruta del audio (apagado = filtro transparente).
- **Probar de verdad** antes de entregar (ver §8) y decir con honestidad qué quedó sin probar.
- Arreglar la causa, no el síntoma; si no se conoce la causa (falta acceso a la laptop), añadir diagnóstico
  (`eq.py diagnostico`, registros en `~/.cache/lalo-widgets/*.log`) y respaldo automático, y pedir la salida a Lalo.

## 6. Estructura del repositorio

| Carpeta / archivo | Qué es |
|---|---|
| `CLAUDE.md` | Instrucciones para la IA (leer completo). `LEEME.md`: detalle de cada módulo. `PRUEBAS-NUBE.md`: bitácora de pruebas. |
| `instalar.py`, `lanzar.sh`, `empaquetar.py` | Instalador (menú en terminal) y empaquetador → `dist/lalo-widgets-instalador.sh` |
| `parches.py`, `prueba_instalador.py` | Parches sobre end-4 y su prueba (`python3 prueba_instalador.py RUTA/dots/.config`) |
| `comun/` | Base visual compartida: `LiquidPopup`, `Modo`, `Cristal`, `Desenfoque`, `Vidrio`, `Globos`, `Secciones`, `rendimiento.py`, `desenfoque.py` |
| `ajustes/` | Panel de Ajustes (botón en la barra): transparencia, desenfoque, colores, **Modo rendimiento**, secciones de módulos |
| `ventanas/` | Modo de ventanas clásicas / desplazables (Super+Ctrl+Alt+V) |
| `sistema/`, `tareas/` | Barra de sistema (CPU, memoria, discos, extraer USB) y administrador de tareas |
| `multimedia/` | Menú multimedia (sustituye MediaControls), letras |
| `ecualizador/` | EQ gráfico/paramétrico + compresor + RTA (ver §7) |
| `terminal/` | Mini terminal con tmux en la barra lateral (sustituye la pestaña de IA) — solo modo normal |
| `noticias/` | Pestaña de noticias (RSS) — modo optimizado |
| `fotos/` | Gestor de fotos + widget en escritorio (rclone para Google: sin probar) |
| `ola/` | Onda que se mueve con el audio pegada a la barra (cava + shader) |
| `menu/`, `botones/`, `rosa/`, `chrome/` | Menú de apps estilo Windows 11 (Super+Z), botones de ventana (hyprbars), tema rosa, Chrome |
| `fondos-app/` | App de fondos animados `qs -c lalo-fondos` (Wallhaven, MotionBGs, moewalls, Wikimedia, shaders), interfaz «Abanico» y clásica, Super+Shift+W |
| `actualizador/` | Actualiza el sistema cada 15 días con IA local (Ollama) |
| `asistente/` | **Luna**: asistente de voz (Vosk «Oye Luna», faster-whisper, Ollama `qwen3:8b`, voz Piper de Marlene). NO va en el paquete grande: `dist/lalo-luna-prueba.sh` |
| `pozolphone/` | Celular en la laptop con KDE Connect: globo en la barra, app (SMS, fotos, archivos, portapapeles, pantalla scrcpy), panel web |
| `spotify/` | Fila, playlists y búsqueda junto al icono de música (API web, PKCE, puerto local 8767) |
| `pruebas-nube/` | Herramientas del contenedor de pruebas y capturas de evidencia |
| `sudo-al-final.txt`, `pendientes-al-final.txt` | Comandos sudo para Lalo y pendientes de la instalación real |

Rutas en la laptop: QML en `~/.config/quickshell/ii/modules/ii/<módulo>/`, scripts y estado en `~/.config/lalo-widgets/`,
datos en `~/.local/share/lalo-widgets/`, caché en `~/.cache/lalo-widgets/`, servicios en `~/.config/systemd/user/`.

## 7. Estado de cada módulo (resumen; detalle en LEEME.md)

**Modos del instalador:** `normal` (ZBook) = ventanas, apariencia, sistema, multimedia, ecualizador, terminal, fotos, ola,
tareas, menu, fondos, asistente, spotify, pozolphone. `optimizado` (ASUS) = ventanas, apariencia, sistema, multimedia,
noticias, fotos, ola, tareas, menu, botones, rosa, fondos, actualizador, spotify, pozolphone, iconos, chrome.
El modo vive en `~/.config/lalo-widgets/modo`. **Interruptor «Modo rendimiento»** en Ajustes lo cambia en vivo
(`rendimiento.py on|off`): reglas de desenfoque de capas, vidrio prerenderizado, refrescos (sistema 1.5 s→2 s, tareas 2→3 s, cava 30→24 fps…).

**Ecualizador (lo más trabajado últimamente):**
- PipeWire **filter-chain** en `~/.config/pipewire/lalo-eq.conf`, servicio `lalo-eq`, `filter.smart` (se inserta solo
  antes de la salida por defecto); nodos `effect_input.lalo_eq` / `effect_output.lalo_eq`. Compresor SC4 (LADSPA, `swh-plugins`).
- Gráfico de 10 bandas (31 Hz–16 kHz, Q 1.41) con rango **±18 dB**; presets. **Modo paramétrico**: 10 filtros con tipo
  (campana, shelf graves/agudos, pasa bajos/altos, muesca, pasa banda), frecuencia, Q y ganancia; puntos arrastrables.
- Para no cortar el audio al cambiar tipo/modo: cada banda tiene los 7 tipos en paralelo + un `mixer` que elige uno
  (140 biquads + 20 mezcladores). Todo en caliente con `pw-cli set-param` **en bloques de 40 controles** (pw-cli de algunas
  versiones rechaza mensajes grandes: por eso «no ecualizaba» en la laptop; corregido el 9 dic, **pendiente de confirmar por Lalo**).
- Autorreparación en cada cambio: revive el filtro si no hay nodo (`reset-failed` + restart), regresa al filtro la música que
  se salte el ecualizador (`pw-metadata ID target.object effect_input.lalo_eq`), y si el grafo con mezcladores no arranca
  usa el **grafo sencillo** (`~/.config/lalo-widgets/eq-simple`; ahí cambiar tipo/modo sí reinicia).
- Diagnóstico: `python3 ~/.config/lalo-widgets/eq.py diagnostico`; registro `~/.cache/lalo-widgets/eq.log`;
  `journalctl --user -u lalo-eq -n 40 --no-pager`.
- **RTA** (`rta.py`, numpy del venv de end-4): modos Básico (tercios de octava), Medio (1/12 de octava relleno + pico) y
  Avanzado (instantáneo + promedio, cursor con Hz/dB); ventana flotante y «siempre al frente».

**PozolPhone:** KDE Connect por D-Bus (`busctl`), servicio `lalo-pozolphone`, socket `$XDG_RUNTIME_DIR/pozolphone.sock`.
Fotos por SFTP de KDE Connect (en el celular: plugin «Exponer el sistema de archivos» + Android «Acceso a todos los archivos»);
el montaje empieza en la raíz de Android → fotos en `/storage/emulated/0/DCIM`. Selector de carpetas (DCIM, Pictures y
subcarpetas; `fotos_ocultas` en `pozolphone.json`), **visor de fotos dentro de la app** y caché que se borra sola
(`~/.cache/lalo-widgets/pozolphone/`: miniaturas 14 días/150 MB, visor 2 días/300 MB). Sin probar con el Honor real.

**Spotify:** desplegable con fila/playlists/búsqueda; al elegir playlist se reproduce **en segundo plano** (la ventana de
Spotify se manda a `special:minimizadas` con hyprctl; sin probar en Hyprland real). Lalo crea su app en el dashboard de
Spotify y pega solo el Client ID (refresh token dura 180 días; después pide «Conectar» de nuevo).
**App «Música»** (`spotify/app/shell.qml`, `spotify/musica.py`; `qs -c lalo-musica`): reproductor a pantalla completa con el
video oficial de YouTube detrás (mudo, sincronizado), reloj grande, letras, fila/playlists en vidrio y búsqueda en Spotify,
YouTube Music, YouTube y SoundCloud (estos tres suenan en mpv). Audio y video de YouTube sin probar (la nube está bloqueada).

**Mascota «Axo»** (`mascota/`): ajolote dibujado en QML que cuelga del centro de la barra (péndulo, mirada, 14 ánimos y
accesorios mexicanos); su panel líquido tiene Hoy, Foco, Pendientes, Rachas, Orden (Descargas, con deshacer) y Estilo.
Entiende frases en español con `mascota.py`; lo demás se lo pasa a Luna. Sin correo (Lalo no lo quiso).

**Fondos (app):** previsualizaciones que se mueven (video de la tarjeta central en Abanico; al pasar el ratón en la clásica).

**Luna (asistente, solo ZBook):** instrucciones de entrenamiento de voz entregadas (instalar con `dist/lalo-luna-prueba.sh`,
`preparar.sh`, `entrenar-voz.sh` con `PRUEBA=1` primero; 8–12 h en la GPU, se puede cortar y continuar). Sin correr aún en la Quadro.

**Real en la laptop:** Lalo ya instaló y usa la colección. Lo que nunca se pudo probar desde la nube: todo lo que depende de
Hyprland real (gestos, hyprctl, reglas, focus grab, hyprbars), audio real de la laptop, el Honor real, OAuth real de Spotify,
Google Drive/Fotos.

**En espera (no programar hasta que Lalo lo pida):** barras de espectro en el borde inferior del escritorio.

## 8. Entorno de pruebas en la nube (cómo se ha estado trabajando)

Sesiones de **Claude Code en la nube** (claude.ai/code) con el repo clonado en `/home/user/widgets-linux`. Como Hyprland
no arranca sin GPU, se prueba en un **contenedor Docker Arch** con Quickshell y end-4 reales sobre **sway sin pantalla**.
La skill del repo `.claude/skills/pruebas-nube/SKILL.md` lo documenta; resumen:

- Arrancar (también tras cada reinicio de la VM, que pasa seguido):
  ```sh
  rm -f /var/run/docker.pid /var/run/docker/containerd/containerd.pid; (dockerd > /tmp/dockerd.log 2>&1 &); sleep 7
  docker start arch
  (setsid python3 pruebas-nube/herramientas/reenvio.py 34165 PUERTO_DEL_PROXY > /tmp/reenvio.log 2>&1 &)   # PUERTO de $HTTPS_PROXY
  docker exec arch sh /s/arrancar.sh 25
  ```
  Si el audio no queda arriba (pipewire «defunct»): levantar a mano pipewire, wireplumber, pipewire-pulse, el sink nulo
  `salida` y `mpv` con `~/Música/atardecer.flac` (ver `pruebas-nube/herramientas/audio.sh`).
- Si el contenedor no existe: `S=/tmp/pruebas sh pruebas-nube/herramientas/montar-contenedor.sh` (20–30 min; compila Quickshell).
- Dentro: usuario `lalo` (uid 1000), `XDG_RUNTIME_DIR=/run/user/1000`, `WAYLAND_DISPLAY=wayland-1`, 1920×1080, pixman.
  `/repo` = el repo (solo lectura), `/s` = herramientas, capturas en `/out`, end-4 de prueba en `/home/lalo/.config`,
  clon limpio de end-4 en `/s/end4/dots/.config` (para `prueba.py` de cada módulo).
- Herramientas: `correr.sh 25` reinicia end-4 (registro `/out/qs.log`); IPC `qs -c ii ipc call mediaControls open`;
  ratón y capturas con `vp -` (`m X Y`, `d`, `u`, `s MS`, `g NOMBRE`; sin rueda; arrastrar = d + varios m + u);
  teclado con `wtype` (pierde la primera tecla: `wtype -k Shift_L -k TECLA`); `systemctl` falso que solo maneja `lalo-eq`;
  `spotify_falso.py`, `honor_falso.py`, servicios falsos para probar apps con su código real.
- Cuidados: no usar `pkill -f` con patrones que coincidan con el propio shell; nunca `pkill -x qs`; los tipos QML nuevos
  requieren reiniciar Quickshell; el ecualizador se mide con `rta.py basico` del venv de end-4.
- Siempre: respaldar lo que se cambie en el contenedor, probar, **restaurar**, guardar evidencias en `pruebas-nube/<tema>/`.
- Red permitida del entorno: registros de paquetes y wallhaven.cc, w/th.wallhaven.cc, commons/upload.wikimedia.org,
  moewalls.com, motionbgs.com (no thumb.wikimedia.org). Credenciales solo por el mecanismo seguro del entorno.

## 9. Flujo de una tarea típica

1. Leer `CLAUDE.md`, `LEEME.md` y el código del módulo.
2. Cambiar el código (respetando §3–§5). Pruebas de lógica: `python3 MODULO/prueba.py /s/end4/dots/.config` en el contenedor.
3. Copiar al contenedor, reiniciar si hace falta, ejecutar, **capturar y mirar la captura**; medir (CPU, audio, etc.).
4. Restaurar el contenedor. Anotar en `LEEME.md` y `PRUEBAS-NUBE.md`.
5. `python3 empaquetar.py`, commit, `git push origin HEAD:lalo/ligera`.
6. Responder a Lalo en español: qué se arregló y por qué, link del commit, comandos de instalación (+ reinicio de servicio
   si aplica), qué quedó sin probar y qué debe revisar él (o qué salida mandar si sigue fallando).

## 10. Comandos útiles para Lalo (fish)

```
# Instalar / actualizar la colección
curl -fL -o ~/Descargas/lalo-widgets-instalador.sh https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-widgets-instalador.sh
sh ~/Descargas/lalo-widgets-instalador.sh
# App de fondos sola
curl -fL -o ~/Descargas/lalo-fondos-instalador.sh https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-fondos-instalador.sh
sh ~/Descargas/lalo-fondos-instalador.sh
# Luna (instalador de prueba)
curl -fL -o ~/Descargas/lalo-luna-prueba.sh https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-luna-prueba.sh
sh ~/Descargas/lalo-luna-prueba.sh
# Servicios
systemctl --user restart lalo-pozolphone
systemctl --user restart lalo-eq
# Diagnóstico
python3 ~/.config/lalo-widgets/eq.py diagnostico
journalctl --user -u lalo-eq -n 40 --no-pager
qs -c ii log            # registro de Quickshell (verificar con qs --help)
hyprctl configerrors
```

## 11. Pendientes conocidos (al 9 dic 2026)

- Confirmar en la laptop que el ecualizador vuelve a ecualizar (envío en bloques). Si no: pedir `eq.py diagnostico`.
- Confirmar en la laptop: selector de carpetas y visor de PozolPhone con el Honor real; Spotify en segundo plano con Hyprland.
- Entrenamiento de la voz de Luna en la Quadro (Lalo lo ejecuta); Luna todavía fuera del paquete grande.
- `pendientes-al-final.txt`: ajustar el parche de la terminal con el `SidebarLeftContent.qml` real de Lalo, comandos sudo,
  `sidebar.cornerOpen.bottom=false`, probar extraer USB con una memoria sin datos, ventanas desplazables con `hyprctl configerrors`.
- Fondos: según hora/estación/clima; Pixabay y Shadertoy (requieren cuentas/claves de Lalo, nunca en el chat).
- CPU de end-4 con la ola (shader) y del RTA en modo avanzado: medir en la laptop.
