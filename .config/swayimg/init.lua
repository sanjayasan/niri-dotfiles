-- Swayimg configuration (~/.config/swayimg/init.lua)
-- Defaults live in /usr/share/swayimg/example.lua

-- Stable Wayland app_id for Niri window rules
swayimg.appid = "swayimg"

-- Load sibling images from the same directory when opening a single file
swayimg.imagelist.adjacent = true

-- Catppuccin Mocha appearance
swayimg.text.color = 0xffcdd6f4
swayimg.text.background = 0xaa181825
swayimg.viewer.set_window_background(0xff1e1e2e)
swayimg.gallery.window_color = 0xff1e1e2e
swayimg.gallery.unselected_color = 0xff181825
swayimg.gallery.selected_color = 0xff313244
swayimg.gallery.border_color = 0xff89b4fa

-- Switch images with Left / Right arrow keys (PgUp / PgDown still work too)
swayimg.viewer.on_key("left", function()
  swayimg.viewer.open("prev")
end)
swayimg.viewer.on_key("right", function()
  swayimg.viewer.open("next")
end)

-- Pan zoomed images with Shift + Arrow keys (mouse drag and scroll still pan)
swayimg.viewer.on_key("Shift+left", function()
  local pos = swayimg.viewer.get_position()
  swayimg.viewer.set_abs_position(pos.x + 20, pos.y)
end)
swayimg.viewer.on_key("Shift+right", function()
  local pos = swayimg.viewer.get_position()
  swayimg.viewer.set_abs_position(pos.x - 20, pos.y)
end)
swayimg.viewer.on_key("Shift+up", function()
  local pos = swayimg.viewer.get_position()
  swayimg.viewer.set_abs_position(pos.x, pos.y + 20)
end)
swayimg.viewer.on_key("Shift+down", function()
  local pos = swayimg.viewer.get_position()
  swayimg.viewer.set_abs_position(pos.x, pos.y - 20)
end)
