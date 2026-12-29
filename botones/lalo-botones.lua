-- Barra de título con minimizar, maximizar y cerrar (estilo Windows), con el plugin hyprbars.
-- Lo carga ~/.config/hypr/custom/keybinds.lua. Sin el plugin no hace nada (ni da errores).
-- Colores: los del tema de end-4 (colors.json), que cambian con el fondo.
if not (hl.plugin and hl.plugin.hyprbars) then return end

local function colores()
    local ruta = (os.getenv("XDG_STATE_HOME") or (os.getenv("HOME") .. "/.local/state"))
        .. "/quickshell/user/generated/colors.json"
    local f = io.open(ruta, "r")
    local t = f and f:read("a") or ""
    if f then f:close() end
    local function c(nombre, otro)
        local v = t:match('"' .. nombre .. '"%s*:%s*"#(%x%x%x%x%x%x)"')
        return v or otro
    end
    return {
        barra = c("surface_container", "f3e6ee"),
        texto = c("on_surface", "3a2b33"),
        rosa = c("primary", "c2577f"),
        sobreRosa = c("on_primary", "ffffff"),
        suave = c("primary_container", "ffd9e4"),
        sobreSuave = c("on_primary_container", "3e0021"),
    }
end
local k = colores()
local script = (os.getenv("XDG_CONFIG_HOME") or (os.getenv("HOME") .. "/.config")) .. "/lalo-widgets/ventana.sh"

hl.config({
    plugin = {
        hyprbars = {
            bar_height = 28,
            bar_color = "rgb(" .. k.barra .. ")",
            ["col.text"] = "rgb(" .. k.texto .. ")",
            bar_text_size = 10,
            bar_text_font = "Rubik",
            bar_text_align = "left",
            bar_padding = 12,
            bar_button_padding = 8,
            bar_part_of_window = true,
            bar_precedence_over_border = true,
            bar_blur = false,                                   -- nada de desenfoque en vivo
            icon_on_hover = false,
            inactive_button_color = "rgb(" .. k.barra .. ")",
            on_double_click = "sh " .. script .. " maximizar",
        },
    },
})

-- De derecha a izquierda: cerrar, maximizar, minimizar
hl.plugin.hyprbars.add_button({ bg_color = "rgb(" .. k.rosa .. ")", fg_color = "rgb(" .. k.sobreRosa .. ")",
    size = 16, icon = "✕", action = "sh " .. script .. " cerrar" })
hl.plugin.hyprbars.add_button({ bg_color = "rgb(" .. k.suave .. ")", fg_color = "rgb(" .. k.sobreSuave .. ")",
    size = 16, icon = "□", action = "sh " .. script .. " maximizar" })
hl.plugin.hyprbars.add_button({ bg_color = "rgb(" .. k.suave .. ")", fg_color = "rgb(" .. k.sobreSuave .. ")",
    size = 16, icon = "–", action = "sh " .. script .. " minimizar" })

-- Sin barra en lo que no la necesita (paneles de Quickshell, imagen en imagen)
hl.window_rule({ match = { class = "^(org.quickshell)$" }, ["hyprbars:no_bar"] = true })
hl.window_rule({ match = { title = "^(Picture.in.[Pp]icture|Imagen en imagen)$" }, ["hyprbars:no_bar"] = true })
-- Super+Alt+N: ver las ventanas minimizadas (Super+Alt+M ya es «silenciar micrófono» en end-4)
hl.bind("SUPER + ALT + N", hl.dsp.workspace.toggle_special("minimizadas"), { description = "Ventanas minimizadas" })
