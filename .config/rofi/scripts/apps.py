#!/usr/bin/python3
"""Rofi script mode: grouped applets on top + alphanumeric A-Z app launcher."""

import os
import re
import shlex
import subprocess
import sys

DESKTOP_DIRS = [
    os.path.expanduser("~/.local/share/applications"),
    "/usr/local/share/applications",
    os.path.expanduser("~/.local/share/flatpak/exports/share/applications"),
    "/var/lib/flatpak/exports/share/applications",
    "/usr/share/applications",
]

FIELD_CODES = {"%f", "%F", "%u", "%U", "%d", "%D", "%n", "%N", "%i", "%c", "%k", "%v", "%m"}

APPLETS: list[tuple[str, str, str, str]] = [
    (
        "windows",
        "Applet · Windows",
        "preferences-system-windows",
        "rofi -show Windows -modes 'Windows:python3 /home/shido/.config/rofi/scripts/windows.py'",
    ),
    (
        "wifi",
        "Applet · Wi-Fi",
        "network-wireless",
        "rofi -show Wi-Fi -modes 'Wi-Fi:python3 /home/shido/.config/rofi/scripts/wifi.py'",
    ),
    (
        "bluetooth",
        "Applet · Bluetooth",
        "bluetooth",
        "rofi -show Bluetooth -modes 'Bluetooth:python3 /home/shido/.config/rofi/scripts/bluetooth.py'",
    ),
    (
        "wallpaper",
        "Applet · Wallpaper",
        "preferences-desktop-wallpaper",
        "rofi -show Wallpaper -modes 'Wallpaper:python3 /home/shido/.config/rofi/scripts/wallpaper.py' -theme /home/shido/.config/rofi/wallpaper.rasi",
    ),
    (
        "display",
        "Applet · Brightness & Night Light",
        "brightnesssettings",
        "rofi -show Brightness -modes 'Brightness:python3 /home/shido/.config/rofi/scripts/brightness.py,Night Light:python3 /home/shido/.config/rofi/scripts/nightlight.py' -theme-str 'listview { lines: 8; }'",
    ),
    (
        "power",
        "Applet · Power",
        "system-shutdown",
        "sh /home/shido/.local/bin/waybar-session",
    ),
]


def parse_desktop_file(path: str) -> dict[str, str] | None:
    in_entry = False
    data: dict[str, str] = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("["):
                    if line == "[Desktop Entry]":
                        in_entry = True
                        continue
                    if in_entry:
                        break
                    continue
                if in_entry and "=" in line:
                    k, v = line.split("=", 1)
                    data.setdefault(k.strip(), v.strip())
    except OSError:
        return None

    if data.get("Type") != "Application":
        return None
    if data.get("NoDisplay", "").lower() == "true" or data.get("Hidden", "").lower() == "true":
        return None
    if not data.get("Name") or not data.get("Exec"):
        return None
    return data


def collect_apps() -> list[tuple[str, str, str]]:
    seen_ids: set[str] = set()
    apps: list[tuple[str, str, str]] = []

    for base in DESKTOP_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base, followlinks=True):
            for fname in files:
                if not fname.endswith(".desktop"):
                    continue
                full = os.path.join(root, fname)
                rel_id = os.path.relpath(full, base).replace(os.sep, "-")
                if rel_id in seen_ids:
                    continue
                seen_ids.add(rel_id)
                parsed = parse_desktop_file(full)
                if parsed:
                    apps.append((parsed["Name"], parsed.get("Icon", "application-x-executable"), full))

    def nat_key(item: tuple[str, str, str]) -> list[object]:
        return [int(tok) if tok.isdigit() else tok.casefold() for tok in re.split(r"(\d+)", item[0])]

    apps.sort(key=nat_key)
    return apps


def launch_desktop(desktop_path: str) -> None:
    parsed = parse_desktop_file(desktop_path)
    if not parsed:
        return
    try:
        tokens = shlex.split(parsed["Exec"])
    except ValueError:
        tokens = parsed["Exec"].split()
    cmd = [t for t in tokens if t not in FIELD_CODES]
    if not cmd:
        return
    if parsed.get("Terminal", "").lower() == "true":
        cmd = ["kitty", "-e", *cmd]
    subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def launch_applet(shell_cmd: str) -> None:
    wait_and_run = (
        "i=0; while [ $i -lt 30 ] && pgrep -x rofi >/dev/null 2>&1; do sleep 0.03; i=$((i+1)); done; "
        + shell_cmd
    )
    subprocess.Popen(
        ["sh", "-c", wait_and_run],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def print_list() -> None:
    sys.stdout.write("\0prompt\x1fApps\n\0no-custom\x1ftrue\n")
    for key, label, icon, _ in APPLETS:
        sys.stdout.write(f"{label}\0icon\x1f{icon}\x1finfo\x1fapplet:{key}\n")
    for name, icon, path in collect_apps():
        sys.stdout.write(f"{name}\0icon\x1f{icon}\x1finfo\x1fapp:{path}\n")


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "")

    if retv == "1" and info:
        if info.startswith("applet:"):
            key = info.split(":", 1)[1]
            for a_key, _, _, cmd in APPLETS:
                if a_key == key:
                    launch_applet(cmd)
                    break
        elif info.startswith("app:"):
            launch_desktop(info.split(":", 1)[1])
        return 0

    print_list()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
