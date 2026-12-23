# Widgets de Lalo en Windows 10/11

La **misma interfaz** (los mismos archivos QML de end-4 y la colección) corre sobre `nucleo/`, que imita a Quickshell con
PySide6 y traduce los servicios de Linux a los de Windows. Un cambio en los widgets de Linux llega aquí al volver a empaquetar.

Instalar, actualizar o quitar (PowerShell normal, **sin** administrador):

    irm https://raw.githubusercontent.com/LaloPalooza/widgets-linux/lalo/ligera/dist/lalo-widgets-windows.ps1 | iex

Todo queda en `%LOCALAPPDATA%\LaloWidgets`. «Cerrar los widgets» (menú Inicio o Win+Ctrl+Alt+Q) devuelve la barra de Windows;
«Quitar los widgets» además regresa el fondo y el tema que tenías (guardados en `datos\windows-antes.json`) y borra el programa.

## Ajustes → Ventanas
- **Ventanas:** Normales · Mosaico · Columnas (Win+Ctrl+Alt+V cambia entre las tres). Al volver a Normales o cerrar, cada
  ventana regresa a donde estaba. Las abiertas como administrador no se pueden mover.
- **Atajos:** Windows (no se toca nada) · Linux (los de Hyprland). Win+L y Ctrl+Alt+Supr son siempre de Windows.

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
