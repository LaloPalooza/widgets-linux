# Plan: «Teléfono» (Honor 400 ↔ ZBook), propio de la colección

Estado: **fases 1 a 5 programadas** (módulo `pozolphone`, ver LEEME.md § 14); la fase 6 no se hace. Se programa por fases; cada fase se prueba en el contenedor (KDE Connect real,
celular simulado; la página del celular con Chromium emulando un teléfono) y luego Lalo la prueba con el Honor 400.
Diseño original con los colores de end-4 (no copia de la app de Windows).

## Bases (software libre)
- **KDE Connect** (laptop: paquete `kdeconnect`; celular: app «KDE Connect»): notificaciones y respuesta, SMS,
  portapapeles, archivos, batería, música del celular, encontrar celular, comandos, aviso de llamadas, touchpad/teclado.
  Va por la misma red Wi-Fi (puertos 1714-1764 TCP/UDP).
- **scrcpy** + `android-tools`: pantalla del celular con control, audio del celular, cámara como webcam (con
  `v4l2loopback`). Por USB o depuración inalámbrica.
- **Página «Panel» servida por la laptop** (para el celular como monitor y el portapapeles en el celular): se abre en el
  navegador del Honor y se agrega a la pantalla de inicio. Solo en la red local, con un código QR que la empareja
  (sin el código no responde).

## Límites conocidos (Android 15 / MagicOS 9)
- Android no deja que las apps lean el portapapeles en segundo plano: **laptop → celular es automático**;
  **celular → laptop necesita un toque** (botón «Enviar portapapeles» de la notificación de KDE Connect, compartir → KDE
  Connect, o el historial de la página Panel). El historial del lado del celular vive en la página Panel (y en el teclado
  si usa Gboard).
- MagicOS cierra apps en segundo plano: hay que darle a KDE Connect permiso de inicio automático y sin restricción de batería.
- Llamadas con micrófono/bocinas de la laptop (Bluetooth HFP): posible pero frágil en Linux → fase experimental al final.
- No se puede probar con un celular real desde la nube: cada fase lleva su lista de «sin probar».

## Fases
**0. Preparación (Lalo, sin código)** — instalar y emparejar; ver «Qué hace Lalo».

**1. Base + icono en la barra** (popup líquido, junto a la bandeja)
- Batería y señal del celular en el icono; notificaciones recientes con respuesta rápida y descartar; encontrar celular;
  enviar archivos (también arrastrando al icono); controles de la música del celular.
- Servicio propio `telefono.py` (como `luna.py`) que habla con KDE Connect por D-Bus; sección «Teléfono» en Ajustes.

**2. Portapapeles pulido (prioridad de Lalo)**
- Historial único con origen (💻 laptop / 📱 celular), búsqueda, fijar elementos, imágenes y texto, borrar uno o todo.
- Laptop → celular automático al copiar; celular → laptop con un toque; lo que llega del celular entra al historial de
  end-4 (cliphist) y al nuestro. Atajo para abrir el historial. En el celular: el mismo historial en la página Panel,
  un toque copia.
- Privacidad: no guarda lo copiado desde gestores de contraseñas; límite de elementos y caducidad configurables.

**3. App «Teléfono»** (ventana aparte, como la de fondos)
- Mensajes SMS (conversaciones, responder, nuevo mensaje); fotos recientes del celular (arrastrar al escritorio,
  la última captura de pantalla del Honor aparece sola); explorador de archivos del celular.
- Pantalla del celular dentro de la app (scrcpy por Wi-Fi), con audio opcional.

**4. El celular como monitor (página Panel, táctil)**
- En vivo: temperaturas (CPU, GPU, discos), uso de CPU/RAM/GPU por núcleo, red, batería y consumo, ventilador
  (solo lectura), procesos que más gastan; gráficas de los últimos minutos.
- Botones táctiles: música y volumen de la laptop, brillo, bloquear, modo de ventanas, fondo animado, encender/apagar Luna,
  abrir apps, y el portapapeles.
- Opción extra: **segunda pantalla real** (el Honor como monitor extendido de Hyprland por Wi-Fi: salida virtual de
  Hyprland + `wayvnc`, táctil).

**5. Luna con el teléfono**
- «Oye Luna, ¿qué me escribió Marlene?», «contéstale que ya voy», «¿cuánta batería tiene mi celular?», «encuentra mi
  celular», «manda esta foto a mi celular». Al entrar una llamada pausa la música de la laptop (y Luna lo avisa).

**6. Extras y experimentos**
- Cámara del celular como webcam (scrcpy + v4l2loopback; paquete y módulo con sudo).
- Notificaciones de la laptop en el celular (p. ej. «terminó el entrenamiento de la voz», «actualización lista»).
- Celular como touchpad, teclado y control de presentaciones; comandos rápidos desde el celular.
- Bloquear la laptop al alejarte con el celular (experimental).
- Llamadas desde la laptop por Bluetooth (experimental).

## Qué hace Lalo (fase 0)
Celular (nombres aproximados en MagicOS):
1. Instalar «KDE Connect» desde Google Play.
2. Ajustes → Aplicaciones → Inicio de aplicaciones → KDE Connect: gestionar manualmente y activar inicio automático,
   inicio secundario y ejecución en segundo plano. Ajustes → Batería → KDE Connect: sin restricciones.
3. Dentro de KDE Connect: dar permisos de notificaciones, SMS, contactos, teléfono y archivos cuando los pida.
4. Para la pantalla del celular: Ajustes → Acerca del teléfono → tocar 7 veces «Número de compilación»; luego
   Sistema → Opciones de desarrollador → activar «Depuración USB» y «Depuración inalámbrica».

Laptop: el instalador del módulo dará los comandos sudo (paquetes `kdeconnect scrcpy android-tools`, y abrir puertos del
firewall si está activo). Emparejar desde la app del celular con la laptop en la misma red Wi-Fi.

## Instalación y pruebas
- Módulo nuevo `telefono` en el instalador (con respaldo, «No» por defecto, sin cerrar programas); ZBook primero, la ASUS
  en modo optimizado después (sin gráficas pesadas).
- Contenedor: KDE Connect real con un dispositivo simulado; capturas del programa corriendo; la página Panel con
  Chromium emulando un teléfono. Sin probar hasta la laptop: el Honor real, scrcpy, la segunda pantalla y las llamadas.
