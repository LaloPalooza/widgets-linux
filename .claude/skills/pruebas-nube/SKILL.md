---
name: pruebas-nube
description: Sistema de pruebas de la colección de widgets de Lalo en la nube (contenedor Arch con sway sin pantalla, Quickshell 0.3.2 y end-4 21733c3 con la colección instalada) y la configuración actual de la laptop de Lalo. Úsala para levantar o reconstruir el contenedor, ejecutar end-4 o la app de fondos de verdad, hacer clics y capturas, medir CPU, o para saber qué tiene instalado Lalo.
---

# Sistema de pruebas en la nube y configuración de Lalo

Reglas: las de `CLAUDE.md` (español, nada de maquetas: solo capturas del programa corriendo, avisar lo no probado).

## 1. ¿El contenedor ya existe?
```sh
pgrep -x dockerd || (dockerd > /tmp/dockerd.log 2>&1 &); sleep 6
docker ps -a --format '{{.Names}} {{.Status}}'
```
- **Existe (`arch`)**: `docker start arch`, reenvío del proxy (paso 2) y `docker exec arch sh /s/arrancar.sh 25`.
- **No existe** (sesión nueva; la VM se reclama al quedar inactiva): reconstruir con
  `S=/tmp/pruebas sh pruebas-nube/herramientas/montar-contenedor.sh` (~20-30 min; compila Quickshell).
  Ese script reúne los comandos con que se armó el contenedor original; no se ha ejecutado de corrido: revisar
  cada paso si falla. Si la red bloquea un host (espejo de Arch, github.com, git.outfoxxed.me), parar y avisar.

## 2. Red
- El contenedor usa `--network host` y el proxy en `127.0.0.1:34165`. El puerto real del proxy de la VM cambia
  entre sesiones (`echo $HTTPS_PROXY`); si no es 34165:
  `(setsid python3 pruebas-nube/herramientas/reenvio.py 34165 PUERTO_REAL > /tmp/reenvio.log 2>&1 &)`
- Hosts permitidos en el entorno `widgets-linux`: wallhaven.cc, th/w.wallhaven.cc, commons.wikimedia.org,
  upload.wikimedia.org, moewalls.com, motionbgs.com. **No** thumb.wikimedia.org (miniaturas de Commons).
- Para que la app de fondos/FFmpeg salgan a internet dentro del contenedor, exportar también
  `http_proxy=http://127.0.0.1:34165 https_proxy=http://127.0.0.1:34165`.

## 3. Dentro del contenedor
- Usuario `lalo` (uid 1000), `XDG_RUNTIME_DIR=/run/user/1000`, `WAYLAND_DISPLAY=wayland-1`, sway headless
  1920x1080 con pixman y `LIBGL_ALWAYS_SOFTWARE=1`. Audio: dbus + pipewire + wireplumber + sink nulo `salida`;
  mpv reproduce `~/Música/atardecer.flac` en bucle (MPRIS).
- `/repo` = este repositorio (solo lectura). `/s` = carpeta de herramientas. Capturas en `/out`.
- end-4 con la colección: `/home/lalo/.config` (copia desechable hecha con `montar.py`). Clon limpio para
  pruebas de lógica: `$S/end4/dots/.config`.

| Tarea | Comando (en la VM) |
|---|---|
| Reiniciar end-4 | `docker exec arch sh /s/correr.sh 25` (registro en `/out/qs.log`) |
| Sesión completa | `docker exec arch sh /s/arrancar.sh 25` |
| IPC de end-4 | `docker exec arch su lalo -c "XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=/run/user/1000/wayland-1 qs -c ii ipc call ..."` |
| Cambiar fondo de end-4 | `docker exec arch su lalo -c "sh /s/fondo Coast"` |
| Ratón y capturas | `printf 'm X Y\ns MS\nd\ns 120\nu\ng NOMBRE\n' \| docker exec -i arch su lalo -c "XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 vp -"` |
| CPU por hilo de end-4 | `docker exec arch sh /s/hilos.sh` |
| Copiar archivos | `docker cp ARCHIVO arch:/home/lalo/...` y `chown lalo` |

`vp`: `m X Y` mover, `d`/`u` botón abajo/arriba (un clic = `d`, `s 120`, `u`), `s MS` esperar, `g NOMBRE`
captura `/out/NOMBRE.png`. Arrastrar = `d` + varios `m` con `s 20` + `u`.

App de fondos (`qs -c lalo-fondos`): instalar con `dist/lalo-fondos-instalador.sh`; IPC `fondos open|quitar|video RUTA`.
Para ver el fondo, mover su ventana: `swaymsg "[title=\"Fondos de pantalla\"] move to workspace 9"`
(con `SWAYSOCK=$(ls /run/user/1000/sway-ipc.*.sock | head -1)`).

Cuidados:
- No usar `pkill -f`/`pgrep -f` con patrones que coincidan con el propio shell; para la app de fondos:
  `pgrep -f '^qs .*-c lalo-fondos$'`. Nunca `pkill -x qs` (también mata end-4).
- Quickshell recarga al cambiar QML, pero no los `.qsb` ni el estado JSON: reiniciar la instancia.
- Shaders: `/usr/lib/qt6/bin/qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 -o X.frag.qsb X.frag`.
- Hyprland no arranca sin GPU: lo que dependa de Hyprland (gestos, `hyprctl`, reglas) queda sin probar aquí.
- Pruebas de lógica: `python3 CARPETA/prueba.py $S/end4/dots/.config`; instalador: `python3 prueba_instalador.py ...`.
- Al terminar: dejar el contenedor corriendo si Lalo lo pide; anotar resultados en `PRUEBAS-NUBE.md`
  y evidencias en `pruebas-nube/rondaN/`.

## 4. Configuración actual de la laptop de Lalo (6 dic 2026)
- HP ZBook 15 G6, CachyOS, Hyprland 0.57.2 (config Lua), Quickshell 0.3.2, end-4 21733c3, shell fish, usuario
  `eduardoo`, pantalla `eDP-1`. `qt6-multimedia-ffmpeg` instalado.
- Instalador grande (`dist/lalo-widgets-instalador.sh`, copia en `~/.local/share/lalo-widgets/instalador`):
  módulos instalados ventanas, apariencia, sistema, multimedia, ecualizador, terminal, fotos, ola, tareas y
  fondos (el 10 ya es obsoleto: hay que quitarlo). Pendiente confirmar que actualizó 5 (EQ sin preamp) y 8
  (ola con shader).
- App de fondos (`dist/lalo-fondos-instalador.sh`) en `~/.config/quickshell/lalo-fondos/`, lanzador
  `lalo-fondos-app.desktop` → `abrir.sh`; estado en `~/.config/lalo-widgets/fondo-animado.json`; videos en
  `~/Vídeos/Fondos animados`. Líneas `-- lalo-fondos` en `~/.config/hypr/custom/execs.lua` (arranque oculto)
  y `rules.lua` (ventana flotante). Pausa confirmada: con ventanas tapando, `vigilar` da 0.96 y la app 0 % CPU.
- end-4 (`qs -c ii`) usaba 10-20 % de CPU con música por la ola; tras el cambio a shader falta medirlo en la laptop.
- Pendiente: fondos según hora/estación/clima; Pixabay y Shadertoy (cuentas y claves de Lalo, nunca en el chat
  ni en el repo); estilo visual de la app de fondos.
