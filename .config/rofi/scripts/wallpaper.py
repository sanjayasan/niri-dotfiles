#!/usr/bin/python3
"""Rofi script mode: visual wallpaper switcher backed by Waypaper / swaybg."""

import hashlib
import os
import subprocess
import sys

WALL_DIR = os.path.expanduser("~/Pictures/Wallpapers")
THUMB_DIR = os.path.expanduser("~/.cache/rofi-wallpapers")
CURRENT_LINK = os.path.expanduser("~/.cache/current-wallpaper")
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif"}


def get_thumb(src_path: str) -> str:
    try:
        from PIL import Image

        os.makedirs(THUMB_DIR, exist_ok=True)
        key = hashlib.sha1(src_path.encode("utf-8")).hexdigest()[:16]
        dst = os.path.join(THUMB_DIR, f"{key}.png")
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src_path):
            return dst
        with Image.open(src_path) as im:
            im.thumbnail((256, 256))
            im.save(dst, "PNG")
        return dst
    except Exception:
        return src_path


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "").strip()

    if retv == "1" and info:
        subprocess.Popen(
            [
                "sh",
                "-c",
                'old=$(pgrep -x swaybg); ln -sf "$1" "$HOME/.cache/current-wallpaper"; swaybg -i "$1" -m fill >/dev/null 2>&1 & sleep 0.2; [ -n "$old" ] && kill $old 2>/dev/null',
                "_",
                info,
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return 0

    sys.stdout.write("\0prompt\x1fWallpaper\n\0no-custom\x1ftrue\n")

    if not os.path.isdir(WALL_DIR):
        sys.stdout.write("\0message\x1f~/Pictures/Wallpapers not found\n")
        return 0

    files = sorted(
        f for f in os.listdir(WALL_DIR)
        if os.path.splitext(f)[1].lower() in EXTS
    )
    current = os.path.realpath(CURRENT_LINK) if os.path.exists(CURRENT_LINK) else ""

    for idx, fname in enumerate(files):
        full = os.path.join(WALL_DIR, fname)
        thumb = get_thumb(full)
        if current and os.path.realpath(full) == current:
            sys.stdout.write(f"\0active\x1f{idx}\n")
        sys.stdout.write(f"{fname}\0icon\x1f{thumb}\x1finfo\x1f{full}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
