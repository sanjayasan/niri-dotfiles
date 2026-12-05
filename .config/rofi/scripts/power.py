#!/usr/bin/python3
"""Rofi script mode: session power menu."""

import os
import subprocess
import sys

ACTIONS = [
    ("Lock", "system-lock-screen", ["gtklock", "-d"]),
    ("Sleep", "system-suspend-hibernate", ["systemctl", "suspend"]),
    ("Log Out", "system-log-out", ["niri", "msg", "action", "quit", "--skip-confirmation"]),
    ("Restart", "system-reboot", ["systemctl", "reboot"]),
    ("Shutdown", "system-shutdown", ["systemctl", "poweroff"]),
]


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "").strip()

    if retv == "1" and info:
        for label, _, cmd in ACTIONS:
            if label == info:
                subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                break
        return 0

    sys.stdout.write("\0prompt\x1fPower\n\0no-custom\x1ftrue\n")
    for label, icon, _ in ACTIONS:
        sys.stdout.write(f"{label}\0icon\x1f{icon}\x1finfo\x1f{label}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
