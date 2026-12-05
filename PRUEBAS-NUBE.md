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
| Agregar al escritorio: Ecualizador, Multimedia, Terminal, Ajustes, Sistema | ✔ los 5 | 15 |
| Arrastrar un widget del escritorio y guardar la posición | ✔ `ajustes-escritorio.json` | 14 |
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
