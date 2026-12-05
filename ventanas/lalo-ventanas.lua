-- Modo de ventanas de la colección: "clasicas" (como estaban) o "desplazables".
-- Va en ~/.config/hypr/custom/ y se carga al final de custom/keybinds.lua.
-- En modo clásico no cambia nada: solo añade el atajo para alternar.
local dir = (os.getenv("XDG_CONFIG_HOME") or (os.getenv("HOME") .. "/.config")) .. "/lalo-widgets"

hl.bind("SUPER + CTRL + ALT + V", hl.dsp.exec_cmd("sh '" .. dir .. "/ventanas.sh' alternar"),
    { description = "Ventanas: alternar clásicas/desplazables" })

local file = io.open(dir .. "/ventanas", "r")
local mode = file and file:read("*l")
if file then file:close() end
if mode ~= "desplazables" then return end

hl.config({
    general = { layout = "scrolling" },
    scrolling = { column_width = 0.5, fullscreen_on_one_column = true },
})

local function bind(keys, message, description, repeating)
    hl.unbind(keys)
    hl.bind(keys, hl.dsp.layout(message), { description = description, repeating = repeating or false })
end

-- Reemplazan a splitratio, que solo sirve en el modo clásico
bind("SUPER + Semicolon", "colresize -0.1", "Columna más angosta", true)
bind("SUPER + Apostrophe", "colresize +0.1", "Columna más ancha", true)
-- Antes mandaban la ventana a otro workspace; eso sigue en SUPER + ALT + rueda
bind("SUPER + SHIFT + mouse_down", "move +col", "Deslizar a la columna siguiente")
bind("SUPER + SHIFT + mouse_up", "move -col", "Deslizar a la columna anterior")
-- Combinaciones libres en end-4
bind("SUPER + ALT + Up", "colresize +conf", "Siguiente ancho fijo")
bind("SUPER + ALT + Down", "colresize -conf", "Ancho fijo anterior")
bind("SUPER + ALT + Left", "swapcol l", "Intercambiar columna a la izquierda")
bind("SUPER + ALT + Right", "swapcol r", "Intercambiar columna a la derecha")

-- 3 dedos: en horizontal desliza las columnas, en vertical sigue moviendo la ventana
hl.gesture({ fingers = 3, direction = "swipe", action = "unset" })
hl.gesture({ fingers = 3, direction = "horizontal", action = "scroll_move" })
hl.gesture({ fingers = 3, direction = "vertical", action = "move" })
