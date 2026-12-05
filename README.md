# Niri Dotfiles

Personal Fedora Niri desktop configuration (excluding Zsh/Starship). Vibe coded by Gemini Hydrogen High.

## Included

- `.config/niri/` — Niri config, keybindings, and window rules
- `.config/waybar/` — Waybar config and Catppuccin Mocha Blue styling
- `.config/rofi/` — Rofi theme and custom script applets (`apps`, `files`, `clipboard`, `windows`, `wifi`, `bluetooth`, `brightness`, `nightlight`, `wallpaper`, `power`, `shortcuts`)
- `.config/kitty/`, `mako/`, `gtklock/`, `swayidle/`, `swayimg/`, `fastfetch/`
- `.config/gtk-3.0/`, `gtk-4.0/`, `qt6ct/`, `fontconfig/`, `xdg-desktop-portal/`, `autostart/nm-applet.desktop`, `mimeapps.list`
- `.local/bin/` — Desktop helper scripts (`cliphist-watch`, `display-control`, `niri-float-popups`, `screenshot-clip`, `thunar-copy-path`, `waybar-power`, `waybar-session`, `waybar-sysmon`)
- `etc/greetd/config.toml` — `greetd` + `tuigreet` configuration backup

## Restoring

Copy `.config/` and `.local/bin/` into `$HOME/` (or symlink with `stow .` for user files; install `etc/greetd/config.toml` separately to `/etc/greetd/config.toml` with `sudo`).
