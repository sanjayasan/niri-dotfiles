#!/usr/bin/python3
"""Rofi script mode: Wi-Fi switcher with network submenu backed by NetworkManager."""

import os
import subprocess
import sys


def run_nmcli(*args: str) -> str:
    res = subprocess.run(
        ["nmcli", *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout


def saved_connections() -> set[str]:
    out = run_nmcli("-t", "-f", "NAME", "connection", "show")
    return {line.strip() for line in out.splitlines() if line.strip()}


def spawn_connect(ssid: str, secured: bool) -> None:
    helper = (
        "import subprocess, sys\n"
        "ssid, secured = sys.argv[1], sys.argv[2] == '1'\n"
        "saved = subprocess.run(['nmcli', '-t', '-f', 'NAME', 'connection', 'show'], "
        "capture_output=True, text=True).stdout.splitlines()\n"
        "if ssid in saved:\n"
        "    r = subprocess.run(['nmcli', 'connection', 'up', ssid], capture_output=True, text=True)\n"
        "elif not secured:\n"
        "    r = subprocess.run(['nmcli', 'device', 'wifi', 'connect', ssid], capture_output=True, text=True)\n"
        "else:\n"
        "    p = subprocess.run(['rofi', '-dmenu', '-password', '-p', f'Password ({ssid})', "
        "'-theme-str', 'listview { lines: 0; } mode-switcher { enabled: false; }'], "
        "capture_output=True, text=True)\n"
        "    if p.returncode != 0 or not p.stdout.strip():\n"
        "        raise SystemExit(0)\n"
        "    r = subprocess.run(['nmcli', 'device', 'wifi', 'connect', ssid, 'password', p.stdout.rstrip('\\n')], "
        "capture_output=True, text=True)\n"
        "msg = f'Connected to {ssid}' if r.returncode == 0 else (r.stderr.strip() or f'Failed to connect to {ssid}')\n"
        "subprocess.run(['notify-send', 'Wi-Fi', msg], check=False)\n"
    )
    subprocess.Popen(
        ["python3", "-c", helper, ssid, "1" if secured else "0"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def spawn_simple(args: list[str], ok_msg: str, err_msg: str) -> None:
    helper = (
        "import subprocess, sys\n"
        "ok_msg, err_msg, *cmd = sys.argv[1:]\n"
        "r = subprocess.run(cmd, capture_output=True, text=True)\n"
        "msg = ok_msg if r.returncode == 0 else (r.stderr.strip() or err_msg)\n"
        "subprocess.run(['notify-send', 'Wi-Fi', msg], check=False)\n"
    )
    subprocess.Popen(
        ["python3", "-c", helper, ok_msg, err_msg, *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def print_networks(rescan: bool = False) -> None:
    radio = run_nmcli("radio", "wifi").strip()
    sys.stdout.write("\0prompt\x1fWi-Fi\n\0message\x1f\n\0no-custom\x1ftrue\n")

    if radio != "enabled":
        sys.stdout.write("Turn Wi-Fi On\0icon\x1fnetwork-wireless\x1finfo\x1fenable\n")
        return

    sys.stdout.write("Rescan Wi-Fi\0icon\x1fview-refresh\x1finfo\x1frescan\n")
    sys.stdout.write("Turn Wi-Fi Off\0icon\x1fnetwork-wireless-offline\x1finfo\x1fdisable\n")

    scan_mode = "yes" if rescan else "no"
    raw = run_nmcli(
        "-t", "-f", "IN-USE,SIGNAL,SECURITY,SSID",
        "device", "wifi", "list", "--rescan", scan_mode,
    )
    seen: dict[str, tuple[bool, int, str]] = {}
    for line in raw.splitlines():
        parts = line.split(":", 3)
        if len(parts) < 4:
            continue
        in_use_s, sig_s, sec, ssid = parts
        ssid = ssid.strip()
        if not ssid:
            continue
        in_use = in_use_s.strip() == "*"
        try:
            sig = int(sig_s)
        except ValueError:
            sig = 0
        prev = seen.get(ssid)
        if prev is None or in_use or sig > prev[1]:
            seen[ssid] = (in_use, sig, sec.strip() or "Open")

    items = sorted(seen.items(), key=lambda kv: (not kv[1][0], -kv[1][1], kv[0].lower()))

    for ssid, (in_use, sig, sec) in items:
        secured = "0" if sec in ("--", "Open", "") else "1"
        if in_use:
            label = f"{ssid}  ({sig}% · {sec} · Connected)"
            active_flag = "\x1factive\x1ftrue"
        else:
            label = f"{ssid}  ({sig}% · {sec})"
            active_flag = ""
        info = f"menu:{'1' if in_use else '0'}:{secured}:{sig}:{sec}:{ssid}"
        sys.stdout.write(f"{label}\0icon\x1fnetwork-wireless\x1finfo\x1f{info}{active_flag}\n")


def print_ssid_menu(in_use: bool, secured: bool, sig: str, sec: str, ssid: str) -> None:
    saved = ssid in saved_connections()
    status = "Connected" if in_use else ("Saved" if saved else "Not saved")

    sys.stdout.write(f"\0prompt\x1f{ssid}\n")
    sys.stdout.write(f"\0message\x1f{ssid} — {status} · Signal: {sig}% · {sec}\n")
    sys.stdout.write("\0no-custom\x1ftrue\n")

    if in_use:
        sys.stdout.write(f"Disconnect\0icon\x1fnetwork-wireless-offline\x1finfo\x1fdisconnect:{ssid}\n")
    else:
        sys.stdout.write(
            f"Connect\0icon\x1fnetwork-wireless\x1finfo\x1fconnect:{'1' if secured else '0'}:{ssid}\n"
        )

    if saved:
        sys.stdout.write(f"Forget Network\0icon\x1fedit-delete\x1finfo\x1fforget:{ssid}\n")

    sys.stdout.write("Back\0icon\x1fgo-previous\x1finfo\x1fback\n")


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "")

    if retv == "1" and info:
        if info == "back":
            print_networks()
        elif info == "enable":
            run_nmcli("radio", "wifi", "on")
            print_networks()
        elif info == "disable":
            run_nmcli("radio", "wifi", "off")
        elif info == "rescan":
            print_networks(rescan=True)
        elif info.startswith("menu:"):
            _, in_use_s, sec_flag, sig, sec, ssid = info.split(":", 5)
            print_ssid_menu(in_use_s == "1", sec_flag == "1", sig, sec, ssid)
        elif info.startswith("disconnect:"):
            ssid = info.split(":", 1)[1]
            spawn_simple(["nmcli", "connection", "down", ssid], f"Disconnected {ssid}", f"Failed to disconnect {ssid}")
        elif info.startswith("forget:"):
            ssid = info.split(":", 1)[1]
            spawn_simple(["nmcli", "connection", "delete", "id", ssid], f"Forgot {ssid}", f"Failed to forget {ssid}")
        elif info.startswith("connect:"):
            _, secured, ssid = info.split(":", 2)
            spawn_connect(ssid, secured == "1")
        return 0

    print_networks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
