local modifier_codes = { [37] = true, [105] = true, [50] = true, [62] = true, [64] = true, [108] = true, [133] = true, [134] = true }
local modifiers = {
  { 1, "Shift_L", "Shift_R" },
  { 4, "Control_L", "Control_R" },
  { 8, "Alt_L", "Alt_R", "Meta_L", "Meta_R" },
  { 64, "Super_L", "Super_R" },
}
local hold_ms, release_ms = 350, 10
local shown, pending = 0, nil

local function held()
  local mask = 0
  for _, modifier in ipairs(modifiers) do
    for index = 2, #modifier do
      if hl.is_key_down(modifier[index]) then
        mask = mask + modifier[1]
        break
      end
    end
  end
  return mask
end

local function report_after(delay)
  local token = {}
  pending = token
  hl.timer(function()
    if pending ~= token then return end
    pending = nil
    local mask = held()
    if mask == shown then return end
    shown = mask
    hl.dispatch(hl.dsp.event("backlight:" .. mask))
  end, { timeout = delay, type = "oneshot" })
end

hl.on("input.keyboard.key", function(code, _, state)
  if modifier_codes[code] then
    report_after((state == 1 or shown == 0) and hold_ms or release_ms)
  elseif state == 1 and shown == 0 then
    pending = nil
  end
end)

local held_down = { locked = true, repeating = true }
local up, down = { ipc = "jonaprieto.backlight.up" }, { ipc = "jonaprieto.backlight.down" }
o.rebind("XF86KbdBrightnessUp", "Keyboard brightness up", up, held_down)
o.rebind("XF86KbdBrightnessDown", "Keyboard brightness down", down, held_down)
o.rebind("CTRL + XF86MonBrightnessUp", "Keyboard brightness up", up, held_down)
o.rebind("CTRL + XF86MonBrightnessDown", "Keyboard brightness down", down, held_down)
local toggle = { ipc = "jonaprieto.backlight.toggle" }
o.rebind("XF86KbdLightOnOff", "Keyboard backlight on/off", toggle, { locked = true })
o.bind("F8", "Keyboard backlight on/off", toggle, {
  locked = true,
  device = { inclusive = true, list = { "at-translated-set-2-keyboard" } },
})
