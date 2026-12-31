-- The active theme, read the way Omarchy's workspace-modes.lua reads it.
-- omarchy-theme-set reloads Hyprland, so a new theme is picked up here too.
local function theme()
  local colors = {}
  local file = io.open(os.getenv("HOME") .. "/.local/state/omarchy/current/theme/colors.toml", "r")
  if file then
    for line in file:lines() do
      local key, value = line:match('^%s*([%w_]+)%s*=%s*"#(%x%x%x%x%x%x)"')
      if key then colors[key] = value end
    end
    file:close()
  end
  return colors
end

-- WCAG contrast of the foreground at this opacity over the background.
local function contrast(foreground, background, alpha)
  local function luminance(hex, under)
    local total = 0
    for i, weight in ipairs({ 0.2126, 0.7152, 0.0722 }) do
      local c = tonumber(hex:sub(i * 2 - 1, i * 2), 16)
      if under then c = c * alpha + tonumber(under:sub(i * 2 - 1, i * 2), 16) * (1 - alpha) end
      c = c / 255
      total = total + weight * (c <= 0.04045 and c / 12.92 or ((c + 0.055) / 1.055) ^ 2.4)
    end
    return total
  end
  local a, b = luminance(foreground, background) + 0.05, luminance(background) + 0.05
  return math.max(a, b) / math.min(a, b)
end

-- The faded title of an unfocused window stays readable on every theme and on
-- weak or mirrored screens: at least 70% opacity, more where 4.5:1 needs it.
local function title_alpha(foreground, background)
  local percent = 70
  while percent < 100 and contrast(foreground, background, percent / 100) < 4.5 do
    percent = percent + 5
  end
  return string.format("%02x", math.floor(percent * 255 / 100 + 0.5))
end

-- Keep the Omarchy renderer, button actions and CSD exclusions.
if hl.plugin.hyprbars then
  local colors = theme()
  local background = colors.background or "1a1b26"
  local foreground = colors.foreground or "c0caf5"

  hl.config({ plugin = { hyprbars = {
    bar_title_enabled = true,
    bar_text_align = "center",
    bar_buttons_alignment = "left",
    -- Omarchy leaves both unset, so focus showed only in the border. An
    -- unfocused bar sinks into the window and its title fades.
    bar_color_inactive = "rgb(" .. background .. ")",
  } } })
  hl.window_rule({ match = { focus = false }, ["hyprbars:title_color"] = "rgba(" .. foreground .. title_alpha(foreground, background) .. ")" })
end

hl.config({ general = { snap = { enabled = true } } })
if hl.plugin.confined_floats then
  -- Confined Floats caps windows at 99% of the usable area. Let Hyprland
  -- size fullscreen and maximized windows, even when they remain floating.
  hl.window_rule({ match = { float = true, fullscreen = false }, ["confined-floats:confine"] = true })
end

-- No compositor plugin is loaded from Lua before its ABI has been checked.
hl.on("hyprland.start", function()
  hl.exec_cmd('python3 "$HOME/.config/omafloat/native.py"')
  hl.exec_cmd('python3 "$HOME/.config/omafloat/integrations.py" --startup')
end)

dofile(os.getenv("HOME") .. "/.config/omarchy/plugins/zc.app-switcher/hyprland.lua")

-- One persistent layout for all numbered workspaces, including new monitors.
o.rebind("SUPER + L", "OmaFloat: floating / tiling", 'python3 "$HOME/.config/omafloat/layout.py"')
if omarchy_default_bindings ~= false then
  hl.unbind("SUPER + ALT + L")
  hl.unbind("XF86Display")
end

-- A click on the already selected workspace normally cycles its layout by
-- calling o.workspace_mode through hyprctl eval. Reject that per-workspace
-- request before Omarchy saves an exception. A reload rebuilds the helpers
-- before reading default.lua, so the global choice still uses Omarchy itself.
local workspace_mode = o.workspace_mode
o.workspace_mode = function(spec)
  if spec.workspace ~= nil then
    error("OmaFloat: use Super+L to change the layout on all workspaces")
  end
  return workspace_mode(spec)
end

-- Mouse gestures are not available to everyone, so each action has a key too.
local function overview()
  if hl.plugin.hymission then hl.plugin.hymission.toggle("forceall") end
end
o.bind("SUPER + E", "OmaFloat: all windows", overview)
if omarchy_default_bindings ~= false then
  -- The stock Apps shortcut targets omarchy.dock, disabled by the profile.
  o.rebind("SUPER + ALT + SPACE", "OmaFloat: Apps", { panel = "io.github.andyweiboan.launchpad" })
end
o.bind("SUPER + SHIFT + E", "OmaFloat: Search",
  "omarchy-shell shell toggle io.github.maajix.spotlight '{}'")
o.bind("SUPER + D", "OmaFloat: show desktop", 'python3 "$HOME/.config/omafloat/desktop.py" desktop')

-- Snap the focused floating window inside the area the bar leaves free.
-- Position and size are for the window itself, so the titlebar goes above it.
local MARGIN, TITLEBAR = 10, 30
local function snap(column, columns)
  return function()
    local window = hl.get_active_window()
    local monitor = window and window.monitor
    if not monitor or not window.floating or (window.fullscreen or 0) ~= 0 then return end
    local width = math.floor(monitor.width / monitor.scale + 0.5)
    local height = math.floor(monitor.height / monitor.scale + 0.5)
    if (monitor.transform or 0) % 2 == 1 then width, height = height, width end
    local reserved = monitor.reserved or {}
    local top = hl.plugin.hyprbars and TITLEBAR or 0
    local free = width - (reserved.left or 0) - (reserved.right or 0) - MARGIN * (columns + 1)
    local each = math.floor(free / columns)
    hl.dispatch(hl.dsp.window.resize({ x = each, relative = false, window = window,
      y = height - (reserved.top or 0) - (reserved.bottom or 0) - top - MARGIN * 2 }))
    hl.dispatch(hl.dsp.window.move({ relative = false, window = window,
      x = (monitor.x or 0) + (reserved.left or 0) + MARGIN + column * (each + MARGIN),
      y = (monitor.y or 0) + (reserved.top or 0) + MARGIN + top }))
  end
end
o.bind("SUPER + CTRL + ALT + LEFT", "OmaFloat: snap left", snap(0, 2))
o.bind("SUPER + CTRL + ALT + RIGHT", "OmaFloat: snap right", snap(1, 2))
o.bind("SUPER + CTRL + ALT + UP", "OmaFloat: fill the screen", snap(0, 1))

-- `omafloat --effects reduced` leaves this marker.
local state = os.getenv("XDG_STATE_HOME")
if not state or state == "" then state = os.getenv("HOME") .. "/.local/state" end
local reduced = io.open(state .. "/omafloat/reduced-effects", "r")
if reduced then
  reduced:close()
  hl.config({ animations = { enabled = false }, decoration = { blur = { enabled = false } } })
  if hl.plugin.hyprglass then hl.config({ plugin = { hyprglass = { enabled = false } } }) end
end

-- With the default gestures turned off, the user owns every gesture. Unsetting
-- one that was never defined, or defining over theirs, is a config error that
-- would roll the installation back.
if omarchy_default_gestures ~= false then
  local function gesture(fingers, direction, action)
    hl.gesture({ fingers = fingers, direction = direction, action = "unset" })
    hl.gesture({ fingers = fingers, direction = direction, action = action })
  end

  gesture(3, "up", overview)
  gesture(3, "down", function()
    hl.exec_cmd('python3 "$HOME/.config/omafloat/desktop.py" desktop')
  end)
  gesture(4, "left", function() hl.dispatch(hl.dsp.focus({ workspace = "r-1" })) end)
  gesture(4, "right", function() hl.dispatch(hl.dsp.focus({ workspace = "r+1" })) end)
end

-- Keep the lid-lock policy intact until the user explicitly chooses Clamshell.
hl.unbind("switch:on:Lid Switch")
o.bind("switch:on:Lid Switch", nil,
  '"$HOME/.config/omarchy/plugins/seabass.clamshell/scripts/clamshell" lid-close',
  { locked = true })
