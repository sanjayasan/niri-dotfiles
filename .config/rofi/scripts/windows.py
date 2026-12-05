#!/usr/bin/python3
"""Rofi script mode: list and focus open Niri windows."""

import json
import os
import subprocess
import sys


def spawn_bg(cmd: list[str]) -> None:
    subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "").strip()

    if retv == "1" and info:
        spawn_bg(["niri", "msg", "action", "focus-window", "--id", info])
        return 0

    try:
        raw = subprocess.check_output(
            ["niri", "msg", "--json", "windows"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        windows = json.loads(raw)
    except Exception:
        sys.stdout.write("\0prompt\x1fWindows\n\0message\x1fCould not query niri windows\n")
        return 0

    windows.sort(key=lambda w: (w.get("workspace_id") or 0, not w.get("is_focused")))
    sys.stdout.write("\0prompt\x1fWindows\n\0no-custom\x1ftrue\n")

    active_idx = next((i for i, w in enumerate(windows) if w.get("is_focused")), None)
    if active_idx is not None:
        sys.stdout.write(f"\0active\x1f{active_idx}\n")

    for win in windows:
        wid = win.get("id")
        ws = win.get("workspace_id") or "-"
        app_id = (win.get("app_id") or "application-x-executable").strip()
        title = (win.get("title") or app_id).replace("\n", " ")
        sys.stdout.write(f"[WS {ws}] {title}\0icon\x1f{app_id}\x1finfo\x1f{wid}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
