# Widgets de Lalo en Windows 10/11

La **misma interfaz** (los mismos archivos QML de end-4 y la colección) corre sobre `nucleo/`, que imita a Quickshell con
PySide6 y traduce los servicios de Linux a los de Windows. Un cambio en los widgets de Linux llega aquí al volver a empaquetar.

Instalar, actualizar o quitar (PowerShell normal, **sin** administrador):

    irm https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-widgets-windows.ps1 | iex

Todo queda en `%LOCALAPPDATA%\LaloWidgets`. «Cerrar los widgets» (menú Inicio o Win+Ctrl+Alt+Q) devuelve la barra de Windows;
«Quitar los widgets» además regresa el fondo y el tema que tenías (guardados en `datos\windows-antes.json`) y borra el programa.

## Actualizaciones
Ajustes → **Actualizaciones** → «Buscar ahora» e «Instalar» (de fábrica *A mano*; también *Avisar* y *Automáticas*). Si la versión nueva no contesta, regresa
sola a la anterior, y hay botón para volver. Ver `LEEME.md` de la raíz, §19.

## Si no aparece la barra
La de Windows solo se oculta cuando la nuestra ya se ve en la pantalla (se compara lo dibujado con el monitor). Si no se ve en unos 17 s, los widgets se reabren
dibujando de otra forma (tarjeta de video → software → OpenGL) y recuerdan la que sirvió (`datos\dibujo`); si ninguna sirve, se queda la barra de Windows. También
vuelve si los widgets se traban (16 s) o se cierran a la fuerza. Para ver la causa: instalador, opción **4 Diagnóstico** (copia el registro).

## Dock de abajo
Es el dock de end-4 (`dock` en su `config.json`), que de fábrica viene apagado; en Linux se queda como lo tenga Lalo. En Windows se enciende **una vez** (marca
`config/lalo-widgets/dock-abajo`), fijo y con el Explorador y las apps ancladas en la barra de Windows. Ajustes → **Dock de abajo**: Fijo · Se asoma · Oculto.
Clic derecho en una app: fijarla o quitarla; clic central: otra ventana. Las apps de la Store ancladas en Windows no se copian: se fijan a mano.

## Ajustes → Ventanas
- **Ventanas:** Normales · Mosaico · Columnas (Win+Ctrl+Alt+V cambia entre las tres). Al volver a Normales o cerrar, cada
  ventana regresa a donde estaba. Las abiertas como administrador no se pueden mover.
- **Atajos:** Windows (no se toca nada) · Linux (los de Hyprland). Win+L y Ctrl+Alt+Supr son siempre de Windows.

## Qué trae y qué no
Igual que en Linux: barra, multimedia con letras, Música (Spotify, YouTube Music, YouTube, SoundCloud y video oficial), panel de Spotify, mascota y su casa,
menú de apps, buscador, sistema, tareas, terminal (PowerShell), noticias, fotos, Fondos (abanico, videos y shaders detrás de los iconos), dock derecho,
paneles de end-4, hoja de atajos, temas según el fondo y los dos modos (normal y optimizado; en los dos el vidrio es prerenderizado).

- **Seguridad (herramientas de Kali):** Ajustes → Seguridad. 47 con winget o Scoop, directo en Windows y sin WSL; las demás (Hydra, John, sqlmap, Aircrack en modo monitor…)
  no tienen versión en esos catálogos. Algunas piden administrador y Defender puede borrar varias: no se le ponen excepciones. «Quitar los widgets» no las quita. Ver `LEEME.md` §20.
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
