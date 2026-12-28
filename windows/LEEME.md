# Widgets de Lalo en Windows 10/11

La **misma interfaz** (los mismos archivos QML de end-4 y la colección) corre sobre `nucleo/`, que imita a Quickshell con
PySide6 y traduce los servicios de Linux a los de Windows. Un cambio en los widgets de Linux llega aquí al volver a empaquetar.

Instalar, actualizar o quitar (PowerShell normal, **sin** administrador):

    irm https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-widgets-windows.ps1 | iex

Todo queda en `%LOCALAPPDATA%\LaloWidgets`. «Cerrar los widgets» (menú Inicio o Win+Ctrl+Alt+Q) devuelve la barra de Windows;
«Quitar los widgets» además regresa el fondo y el tema que tenías (guardados en `datos\windows-antes.json`) y borra el programa.

## Actualizaciones
Ajustes → **Actualizaciones**: *Automáticas* (de fábrica), *Solo avisar* o *Apagadas*. Se instala sola sin pantalla completa, bloqueo ni música; si la versión
nueva no contesta, regresa sola a la anterior, y hay botón para volver. Si cambian los paquetes de Python, espera a que pulses «Instalar». Ver `LEEME.md` §19.

## Ajustes → Ventanas
- **Ventanas:** Normales · Mosaico · Columnas (Win+Ctrl+Alt+V cambia entre las tres). Al volver a Normales o cerrar, cada
  ventana regresa a donde estaba. Las abiertas como administrador no se pueden mover.
- **Atajos:** Windows (no se toca nada) · Linux (los de Hyprland). Win+L y Ctrl+Alt+Supr son siempre de Windows.

## Qué trae y qué no
Igual que en Linux: barra, multimedia con letras, Música (Spotify, YouTube Music, YouTube, SoundCloud y video oficial), panel de Spotify, mascota y su casa,
menú de apps, buscador, sistema, tareas, terminal (PowerShell), noticias, fotos, Fondos (abanico, videos y shaders detrás de los iconos), dock derecho,
paneles de end-4, hoja de atajos, temas según el fondo y los dos modos (normal y optimizado; en los dos el vidrio es prerenderizado).

- **Ecualizador:** la pantalla funciona, pero Windows necesita [Equalizer APO](https://sourceforge.net/projects/equalizerapo/) para filtrar el sonido.
- **No se puede o falta:** iconos de otras apps junto al reloj (abrir la barra de Windows cerrando los widgets), cambiar la pantalla de bloqueo, mostrar las
  notificaciones de otras apps dentro del panel, PozolPhone, actualizador del sistema (Windows Update hace eso) y Luna.
- Los shaders interactivos no siguen al ratón cuando están detrás de los iconos.

## Desarrollo
| Archivo | Qué es |
|---|---|
| `armar.py` | arma `interfaz/` desde end-4 `21733c3` + la colección; `CAMBIOS` y `cambios/` son lo exclusivo de Windows |
| `nucleo/principal.py` | arranque; `ventana.py` capas y clics; `servicios.py` audio, reproductor, ventanas…; `ordenes.py` órdenes de Linux |
| `nucleo/escolta.py` | atajos y acomodo de ventanas (proceso aparte) |
| `nucleo/escritorio.py` | barra de tareas, franja reservada y restauración |
| `guiones/` | versiones para Windows de `sistema.py`, `tareas.py`, `eq.py`, `rta.py`, `term.py`, cava y los colores |
| `empaquetar.py DOTS` | crea `dist/lalo-widgets-windows.zip` y `.ps1` |
| `pruebas/prueba.py` | la corre GitHub Actions en un Windows real: instala, maneja la interfaz, captura y desinstala |
