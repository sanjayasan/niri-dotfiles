#!/usr/bin/python3
"""Searchable desktop & shell shortcuts cheatsheet for Rofi and terminal (--term)."""

import os
import sys

SHORTCUTS: list[tuple[str, str, str]] = [
    # Niri - Launchers & Menus
    ("Niri", "Mod + D", "App launcher (Rofi)"),
    ("Niri", "Mod + Tab", "Window switcher (Rofi)"),
    ("Niri", "Mod + Shift + C", "Clipboard history (Rofi)"),
    ("Niri", "Mod + Shift + W", "Wallpaper picker (Rofi)"),
    ("Niri", "Mod + Return / Mod + T", "Open terminal (Kitty)"),
    ("Niri", "Mod + Shift + Return", "Open floating terminal (Kitty)"),
    ("Niri", "Mod + Alt + L", "Lock screen (gtklock)"),
    ("Niri", "Mod + Shift + E", "Power & session menu (Rofi)"),
    ("Niri", "Mod + /", "Searchable shortcuts cheatsheet (Rofi)"),
    ("Niri", "Mod + Shift + /", "Niri built-in hotkey overlay"),
    # Niri - Navigation, Windows & Workspaces
    ("Niri", "Mod + Q", "Close focused window"),
    ("Niri", "Mod + O", "Toggle workspace overview"),
    ("Niri", "Mod + Arrows / HJKL", "Focus col L/R or win/ws up/down"),
    ("Niri", "Mod+Ctrl + Arrows / HJKL", "Move col L/R or window up/down"),
    ("Niri", "Mod + PgUp/Dn / U / I", "Switch workspace (+Ctrl moves col)"),
    ("Niri", "Mod + 1..9", "Go to workspace 1-9 (+Ctrl moves col)"),
    ("Niri", "Mod + R", "Cycle width (1/3 -> 1/2 -> 2/3 -> 1.0)"),
    ("Niri", "Mod + - / =", "Resize width -10% / +10% (+Shift: H)"),
    ("Niri", "Mod + F / Mod+Shift+F", "Maximize column / Fullscreen window"),
    ("Niri", "Mod + C", "Center focused column"),
    ("Niri", "Mod + [ / ]", "Stack/unstack window in neighbor col"),
    ("Niri", "Mod + W", "Toggle tabbed column display"),
    ("Niri", "Mod + Shift + Space", "Toggle floating window"),
    ("Niri", "Print / Ctrl / Alt+Print", "Screenshot area / screen / window"),
    ("Niri", "Mod + Shift + S", "Region screenshot to clipboard only"),
    # Zsh - History, Search & Editing
    ("Zsh", "Ctrl + R", "Fuzzy-search command history (fzf)"),
    ("Zsh", "Up / Down", "Search history matching typed text"),
    ("Zsh", "Right / Ctrl + E", "Accept full inline autosuggestion"),
    ("Zsh", "Ctrl + Right", "Jump / accept one word forward"),
    ("Zsh", "Ctrl + Left", "Jump one word backward"),
    ("Zsh", "Ctrl + T", "Fuzzy-find file & insert path (fzf)"),
    ("Zsh", "Alt + C", "Fuzzy-find folder & cd into it (fzf)"),
    ("Zsh", "z <name> / zi", "Jump frequent dir / fzf jump (zoxide)"),
    ("Zsh", "Ctrl + A / Home", "Jump to start of command line"),
    ("Zsh", "Ctrl + E / End", "Jump to end of command line"),
    ("Zsh", "Ctrl + W / Ctrl + U", "Delete word / clear to start of line"),
    ("Zsh", "Alt + .", "Insert last arg from previous command"),
    ("Zsh", "Ctrl + L", "Clear terminal screen"),
    # CLI - Aliases & Installed Tools
    ("CLI", "ls / ll / la / lt", "eza icons, details+git, hidden, tree"),
    ("CLI", "cat <file>", "bat syntax-highlighted file viewer"),
    ("CLI", "rg <pattern>", "ripgrep fast recursive text search"),
    ("CLI", "fd <pattern>", "fd fast file/directory finder"),
    ("CLI", "ff", "Run fastfetch system summary"),
    ("CLI", "keys [filter]", "Print this cheatsheet in terminal"),
    ("CLI", "update", "Upgrade dnf + flatpak & reboot check"),
    ("CLI", "copy-fast <src> <dst>", "Fast rsync copy w/ progress & resume"),
    ("CLI", "copy-verify <src> <dst>", "Checksum-verified rsync copy"),
    ("CLI", "hdd-unmount <dir>", "Sync buffers & sudo umount dir"),
    # Kitty
    ("Kitty", "Ctrl+Shift + C / V", "Copy / Paste clipboard"),
    ("Kitty", "Ctrl+Shift + T / W", "New terminal tab / Close tab"),
    ("Kitty", "Ctrl+Shift + Left / Right", "Switch previous / next tab"),
    ("Kitty", "Ctrl+Shift + = / - / Bksp", "Zoom in / out / reset font size"),
    # Swayimg
    ("Swayimg", "Left / Right", "Previous / Next image in folder"),
    ("Swayimg", "Shift + Arrows", "Pan zoomed image"),
    ("Swayimg", "Enter", "Toggle viewer / gallery mode"),
]

CAT_COLORS = {
    "Niri": "\033[1;34m",     # Blue
    "Zsh": "\033[1;35m",      # Magenta/Mauve
    "CLI": "\033[1;32m",      # Green
    "Kitty": "\033[1;36m",    # Cyan/Teal
    "Swayimg": "\033[1;33m",  # Yellow
}
KEY_COLOR = "\033[1;37m"
DESC_COLOR = "\033[0;37m"
RESET = "\033[0m"


def run_term(filters: list[str]) -> int:
    query = " ".join(filters).lower().strip()
    last_cat = None
    for cat, keys, desc in SHORTCUTS:
        haystack = f"{cat} {keys} {desc}".lower()
        if query and query not in haystack:
            continue
        if cat != last_cat:
            if last_cat is not None:
                print()
            color = CAT_COLORS.get(cat, KEY_COLOR)
            print(f"{color}── {cat} ──{RESET}")
            last_cat = cat
        print(f"  {KEY_COLOR}{keys:<26}{RESET} {DESC_COLOR}{desc}{RESET}")
    return 0


def run_rofi() -> int:
    if os.environ.get("ROFI_RETV", "0") != "0":
        return 0

    sys.stdout.write("\0prompt\x1fShortcuts\n\0no-custom\x1ftrue\n")
    for cat, keys, desc in SHORTCUTS:
        sys.stdout.write(f"[{cat:<7}] {keys:<26}  {desc}\n")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--term":
        raise SystemExit(run_term(sys.argv[2:]))
    raise SystemExit(run_rofi())
