-- Workspace numbering follows the active screens, not the physical monitor:
-- a single logical screen (laptop alone, clamshell or mirrored) always uses
-- 1-10; a second extended screen uses 11-20. Omarchy gives each monitor a fixed
-- block, so load its module with one change. Must run before
-- require('default.hypr.omarchy'), so the installer loads it from
-- hyprland.lua instead of from profile.lua. If an update changes the module, stock
-- behaviour is kept.
local name = "default.hypr.monitor-workspaces"
local path = package.searchpath(name, package.path)
local file = path and io.open(path, "r")
if not file then return end
local source = file:read("*a")
file:close()

local anchor = "  local by_connector = {}\n\n  for _, monitor in ipairs(monitors) do\n    local identity"
local patch = [[
  for position, monitor in ipairs(monitors) do
    local identity, wanted = identities[monitor.name], position - 1
    if blocks[identity] ~= wanted then
      for other, block in pairs(blocks) do
        if block == wanted then blocks[other] = blocks[identity] end
      end
      blocks[identity] = wanted
    end
  end

]]

local first, last = source:find(anchor, 1, true)
if not first then return end
local chunk = load(source:sub(1, first - 1) .. patch .. source:sub(first), "@" .. path)
if chunk then package.preload[name] = chunk end
