# Colección de widgets de Lalo: instrucciones para Claude Code

Lee este archivo y `LEEME.md` completos antes de hacer nada.

## Sesión en la nube (si NO estás en la laptop de Lalo)
En una VM de claude.ai/code no aplican las fases de instalación. Objetivo: **ejecutar de verdad** la interfaz.
- Usar un contenedor Arch (Docker). Dentro: Quickshell y end-4 (`end-4/dots-hyprland`, commit `21733c3`),
  con los parches aplicados sobre una copia desechable. Revisar en `sdata/` qué paquetes pide end-4.
- Intentar primero con Hyprland. Si no arranca sin GPU, probar Quickshell con otro compositor sin
  pantalla (por ejemplo sway con `WLR_BACKENDS=headless WLR_RENDERER=pixman`) y dibujo por software.
  Es una idea sin probar; lo que dependa de Hyprland fallará ahí.
- **Nada de simulaciones ni maquetas HTML:** solo capturas del programa corriendo. Si no arranca, decirlo
  con el error. Si la red bloquea una descarga, detenerse y avisar.
- Corregir errores de QML en una rama aparte, sin cambiar el diseño aprobado.
- Entregar `PRUEBAS-NUBE.md`: qué se ejecutó, qué falló, qué se corrigió y qué sigue sin probar.

## Equipo
HP ZBook 15 G6 (i7-9850H, 64 GB, Quadro T1000), CachyOS, Hyprland 0.57 con configuración Lua,
end-4 / illogical-impulse (Quickshell, `~/.config/quickshell/ii`), interfaz en español, shell **fish**.

## Reglas de trabajo (obligatorias)
- Responder en español, directo, conciso y técnico.
- Si Lalo dice "solo responde" o "no hagas nada", no cambiar nada.
- Antes de borrar o sobrescribir, preguntar (por defecto, "No").
- Después de las pruebas, dejar todo como estaba.
- Avisar lo que no se pudo probar.
- **Después de cada cambio que quede bien:** meterlo al instalador (`python3 empaquetar.py`), subirlo a `lalo/ligera` y
  darle a Lalo los dos comandos para instalar (descarga con `curl` de `dist/lalo-widgets-instalador.sh` y `sh ~/Descargas/...`).
  Vale para **los dos modos**: normal (su laptop, la ZBook) y optimizado (ASUS). Cada módulo nuevo va en `MODOS` de
  `instalar.py` en ambos (salvo que Lalo diga otra cosa) y debe verse bien en los dos (vidrio vía `comun/LiquidPopup.qml`/`Modo.qml`).
- **Android (Capa de Lalo, `android/`):** cada cambio que Lalo apruebe en Linux se pasa también al APK en lo que sea
  compatible: `sh android/compilar.sh` (pruebas + `dist/lalo-capa.apk`), subirlo junto con el instalador y darle a Lalo el
  enlace del APK. Lo que Android no permita (o aún no se pase) se **avisa** a Lalo y se anota en `COMPATIBILIDAD`
  (`android/app/src/main/java/mx/lalo/capa/Paneles.kt`) y en `android/LEEME.md`; el cambio se guarda igual en Linux y en las
  demás partes. Misma estética: colores del tema, vidrio y paneles líquidos (`Tema.kt`). Ver `android/LEEME.md`.
- **Windows (`windows/`):** usa los mismos QML; cada cambio aprobado llega ahí al volver a empaquetar (`python3 -I windows/empaquetar.py RUTA/dots`,
  con end-4 `21733c3` **y su submódulo**). Si `armar.py` se detiene, un texto de `CAMBIOS` cambió. Guion nuevo de Python: ver si necesita versión en
  `windows/guiones/`. Subir `dist/lalo-widgets-windows.{ps1,zip}` junto con el instalador y el APK, y revisar la corrida «Windows» de GitHub Actions
  (instala, usa, captura y desinstala en un Windows real). Lo que Windows no permita se avisa y se anota en `windows/LEEME.md`.
- **Actualizaciones desde Ajustes (`novedades/`, `publicar.py`; de fábrica «A mano»):** subir a `dist/` NO llega a los equipos. Solo cuando Lalo diga que un cambio
  quedó bien: empaquetar los tres, commit, push, corrida «Windows» en verde y `python3 publicar.py "Nota corta para Lalo"…`; luego commit y push de
  `dist/novedades.json` (ese push publica). Necesita `android/firma.properties` y la llave (repositorio privado `lalo-capa-firma`; nunca en este).
  Antes de publicar, probar que carga de verdad (contenedor, Windows de GitHub, emulador): en Android no hay vuelta atrás. No cambiar la llave pública
  de `novedades.py`/`Novedades.kt`, ni borrar o reescribir commits publicados: la lista apunta a un commit exacto.
- No escribir contraseñas ni ejecutar `sudo`: darle el comando y él lo ejecuta.
- Los comandos que se le entreguen deben funcionar en fish (sin bloques `<<EOF`).
- El SSD de 512 GB con Windows no se toca. `/mnt/compartido` es un disco NTFS compartido.
- Los cambios propios de Hyprland van en `~/.config/hypr/custom/`.

## Reglas de diseño
- Colores del tema de end-4 (`Appearance`), que cambien en vivo.
- **Anulada:** ya no hay widgets propios en el escritorio ni opciones para agregarlos. Los archivos
  `*DesktopWidget.qml` se conservan pero no se instalan ni se cargan. Los widgets de end-4 no se tocan.
  **Excepción autorizada:** el widget de fotos (`fotos/`), que usa la base `comun/DesktopWidget.qml`.
- Ajustes de módulos nuevos: sección plegable en el panel de Ajustes, registrada en `comun/Secciones.qml`.
- Lo que sale de la barra de tareas es "líquido", pegado a la barra.
- Misma transparencia en todo, controlada desde el panel de Ajustes; ahí van los ajustes futuros.

## Estado real
**Nada se ha ejecutado en este equipo, ni en Quickshell, ni en un Hyprland real.** Esperar errores.
- Probado: motor de la terminal con tmux real; parches sobre end-4 commit `21733c3`.
- Solo con datos o programas simulados: sistema, discos, ecualizador, letras, modo de ventanas.
- Sin ejecutar nunca: todo el QML; mensajes `colresize`/`move`/`swapcol` y gestos del modo desplazable.
- Las imágenes y videos que vio Lalo fueron simulaciones en HTML (diseño aprobado, no prueba de funcionamiento).

## Fase 0: reconocimiento y respaldo (no cambiar la configuración)
1. Anotar versiones de Hyprland y Quickshell, y el commit o versión de end-4.
2. Comprobar que existen los archivos de `parches.ARCHIVOS` (rutas relativas a `~/.config`) y que
   cada función de `parches.py` aplica **en memoria** sin error. No escribir.
3. Revisar `sidebarLeft/SidebarLeftContent.qml`: la app propia de Lalo "Monitor de temperatura" ya lo
   modifica. El parche de la terminal debe conservar esa pestaña.
4. Ver si ya existen `~/.config/lalo-widgets/` o archivos con nombres de la colección.
5. Respaldar en una carpeta nueva con fecha todo lo que se vaya a tocar, con las rutas relativas.
6. Informar a Lalo y esperar su visto bueno.

## Instalador (hecho; probado en la nube, NO en la laptop)
`instalar.py` + `lanzar.sh`; `python3 empaquetar.py` genera `dist/lalo-widgets-instalador.sh` (un solo archivo).
Lalo lo abre con `sh ~/Descargas/lalo-widgets-instalador.sh`: copia el instalador a `~/.local/share/lalo-widgets/instalador`,
crea el lanzador "Instalador de widgets de Lalo" en el menú de apps y lo abre en una terminal (kitty, foot, konsole…).
Menú: instalar por módulo, simular, quitar, comandos sudo (los muestra; solo los ejecuta si Lalo dice "s" y él escribe la
contraseña), estado y restaurar respaldo. Comprueba todos los parches antes de escribir; respaldo en
`~/.config/lalo-widgets/respaldos/FECHA/`; pregunta con "No" por defecto; no cierra programas; no instala `*DesktopWidget.qml`.
`parches.py` ya va por módulo (`MODULOS`, `aplicar()`): cada archivo se recalcula desde su versión limpia
(`quitar()`) con los módulos instalados, así quitar uno conserva los demás y la pestaña "Monitor de temperatura".
Prueba: `python3 prueba_instalador.py RUTA/dots/.config` (por archivo, todas las combinaciones de los módulos que lo tocan).
Fotos, ola, tareas y fondos (versión sencilla, se modificará) ya están en `dist/` (6 dic 2026).
Instalador maestro: en un CachyOS nuevo con KDE, «Primera instalación» instala primero end-4 (commit `21733c3`, con su
`./setup install`) y luego la colección. Luna (`asistente/`) aún NO se empaqueta (lo excluye `empaquetar.py`).

## Rama `lalo/ligera`: modos normal (ZBook) y optimizado (ASUS F556UA)
Ver `LEEME.md` («Modos del instalador»). El modo vive en `~/.config/lalo-widgets/modo`; `parches.MODO` cambia las
reglas de desenfoque; `comun/Modo.qml` y `sistema.py`/`tareas.py` leen el modo para el vidrio y los refrescos.

## Orden de instalación (uno por uno; no seguir si el anterior falla)
Destinos exactos en `LEEME.md`.

1. **Ventanas** sin botón: `ventanas/` + `parches.ventanas`; crear el archivo
   `~/.config/lalo-widgets/ventanas` con `clasicas`. Cambiar con
   `sh ~/.config/lalo-widgets/ventanas.sh alternar` o Super+Ctrl+Alt+V. Revisar `hyprctl configerrors`.
   Probar atajos y gestos con Lalo y volver a clásicas.
2. **Apariencia común + Ajustes**: `comun/`, `ajustes/`, `barra/StyledPopup.qml`, parches de
   transparencia, popups líquidos y desenfoque. Con esto se prueba el botón de modo de ventanas.
3. **Sistema** (barra inferior izquierda). `sidebar.cornerOpen.bottom` debe ser `false`.
   Extraer discos: probar primero con una USB sin datos importantes y con permiso de Lalo.
4. **Multimedia** (sustituye MediaControls).
5. **Ecualizador**: además `python3 eq.py write` y el servicio de usuario `lalo-eq.service`.
6. **Terminal**: reemplaza la pestaña de IA de la barra lateral izquierda.
7. **Fotos** (gestor + widget en el escritorio; `rclone`). Google Drive/Fotos sin probar: credenciales de Lalo.
8. **Ola** de la barra (`cava`).
9. **Tareas** (administrador de tareas en la barra izquierda; necesita Sistema). Sin paquetes nuevos.
10. **Fondos** (selector de fondos de Wallhaven; versión sencilla, estilo pendiente). Sin paquetes nuevos.
11. **Actualizador** (cada 15 días; IA local con Ollama). Comando sudo: `instalar-sistema.sh` (ver `LEEME.md`).
12. **PozolPhone** (KDE Connect con el Honor; servicio `lalo-pozolphone`). Fase 6 del plan: NO hacerla.
13. **Spotify** (fila, playlists y búsqueda junto al icono de música; API web: Lalo crea la app y pega el Client ID).
14. **Mascota** (arañita o ajolote, se elige en Estilo; cuelga de la barra: foco, pendientes, recordatorios, rachas, orden de Descargas). Sin paquetes.
15. **Lateral** (dock de herramientas en la orilla derecha; necesita Sistema). Sin paquetes.
16. **Seguridad** (herramientas de Kali directo en el sistema: pacman + BlackArch, winget/Scoop, Termux; va con Apariencia, sección en Ajustes; `LEEME.md` §20). Sin contenedor ni WSL.

Android (aparte, no es un módulo del instalador): `android/` → `dist/lalo-capa.apk` (launcher con páginas, carpetas por
sección, widgets, isla, dock derecho, recientes y pantalla dividida, página de Sistema, mascota (arañita o ajolote), menú, multimedia, fondos y ajustes). Se instala en el celular abriendo el enlace del APK.

Paquetes y módulos del kernel: `sudo-al-final.txt`. Entregar a Lalo solo la línea del módulo en turno,
para que él la ejecute.

## Cómo probar cada módulo
- Quickshell recarga solo al cambiar archivos: preparar todo antes y copiar de una vez.
- Revisar el registro de Quickshell (ver `qs --help`; probablemente `qs -c ii log`).
- Si la barra no aparece, quitar el módulo o restaurar el respaldo de inmediato
  (Super+Return sigue abriendo la terminal porque lo maneja Hyprland).
- Capturas con `grim` solo con permiso: se ve lo que Lalo tenga en pantalla.
- Pruebas de lógica: usar un clon **limpio** de end-4, nunca `~/.config`:
  `python3 ventanas/prueba.py RUTA/dots/.config` (igual en las demás carpetas).
  La de ventanas necesita `texlua`; la de terminal, `tmux`. Leer cada prueba antes de correrla.
- Anotar en `LEEME.md` cada corrección y lo que quede sin probar.

## No programar todavía
Barras de espectro en el borde inferior del escritorio.
