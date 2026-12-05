#!/usr/bin/python3
"""Rofi script mode: fast home-directory file & folder search powered by fd."""

import os
import subprocess
import sys

HOME = os.path.expanduser("~")
EXCLUDES = (
    ".git",
    "node_modules",
    ".cache",
    ".local/share/Trash",
    ".mozilla",
    ".cargo",
    "__pycache__",
)


def icon_for(path: str, is_dir: bool) -> str:
    if is_dir:
        return "folder"
    ext = os.path.splitext(path)[1].lower()
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"):
        return "image-x-generic"
    if ext in (".mp4", ".mkv", ".webm", ".mov", ".avi"):
        return "video-x-generic"
    if ext in (".mp3", ".flac", ".ogg", ".wav", ".opus", ".m4a"):
        return "audio-x-generic"
    if ext == ".pdf":
        return "application-pdf"
    if ext in (".zip", ".tar", ".gz", ".xz", ".zst", ".7z"):
        return "package-x-generic"
    return "text-x-generic"


def list_files() -> None:
    sys.stdout.write("\0prompt\x1fFiles\n\0no-custom\x1ftrue\n")
    cmd = [
        "fd",
        "--hidden",
        "--follow",
        "--max-depth",
        "5",
        "--max-results",
        "1500",
    ]
    for ex in EXCLUDES:
        cmd.extend(["--exclude", ex])
    cmd.extend([".", HOME])

    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    for raw_path in res.stdout.splitlines():
        path = raw_path.rstrip("/")
        if not path:
            continue
        is_dir = raw_path.endswith("/") or os.path.isdir(path)
        rel = os.path.relpath(path, HOME)
        label = f"{rel}/" if is_dir else rel
        icon = icon_for(path, is_dir)
        sys.stdout.write(f"{label}\0icon\x1f{icon}\x1finfo\x1f{path}\n")


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "").strip()

    if retv == "1" and info:
        subprocess.Popen(
            ["xdg-open", info],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return 0

    list_files()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
