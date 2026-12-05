#!/usr/bin/python3
"""Rofi script mode: Brightness control tab."""

import importlib.machinery
import importlib.util
import os
import sys

BACKEND_PATH = "/home/shido/.local/bin/display-control"
_loader = importlib.machinery.SourceFileLoader("display_control", BACKEND_PATH)
_spec = importlib.util.spec_from_loader("display_control", _loader)
assert _spec is not None
dc = importlib.util.module_from_spec(_spec)
_loader.exec_module(dc)


def meter(ratio: float, width: int = 16) -> str:
    clamped = max(0.0, min(1.0, ratio))
    filled = round(clamped * width)
    return "━" * filled + "─" * (width - filled)


def print_main(keep_selection: bool = False) -> None:
    pct = dc.get_brightness_pct()
    sys.stdout.write("\0prompt\x1fBrightness\n")
    sys.stdout.write(f"\0message\x1fBrightness: {pct}%   {meter(pct / 100.0)}\n")
    sys.stdout.write("\0no-custom\x1ftrue\n")
    if keep_selection:
        sys.stdout.write("\0keep-selection\x1ftrue\n")
    else:
        sys.stdout.write("\0keep-selection\x1ffalse\n")

    sys.stdout.write("Brightness +10%\0icon\x1flist-add\x1finfo\x1fbri:+10\n")
    sys.stdout.write("Brightness +5%\0icon\x1flist-add\x1finfo\x1fbri:+5\n")
    sys.stdout.write("Brightness -5%\0icon\x1flist-remove\x1finfo\x1fbri:-5\n")
    sys.stdout.write("Brightness -10%\0icon\x1flist-remove\x1finfo\x1fbri:-10\n")


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "")

    if retv == "1" and info.startswith("bri:"):
        dc.main(["brightness-delta", info.split(":", 1)[1]])
        print_main(keep_selection=True)
        return 0

    print_main(keep_selection=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
