#!/usr/bin/python3
"""Rofi script mode: Bluetooth switcher with device submenu backed by BlueZ."""

import os
import re
import subprocess
import sys


def run_bt(*args: str, timeout: int = 10) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bluetoothctl", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def spawn_action(kind: str, mac: str, name: str) -> None:
    helper = (
        "import subprocess, sys\n"
        "kind, mac, name = sys.argv[1:4]\n"
        "if kind == 'disconnect':\n"
        "    r = subprocess.run(['bluetoothctl', 'disconnect', mac], capture_output=True, text=True)\n"
        "    ok_msg, err_msg = f'Disconnected {name}', f'Failed to disconnect {name}'\n"
        "elif kind == 'connect':\n"
        "    r = subprocess.run(['bluetoothctl', 'connect', mac], capture_output=True, text=True)\n"
        "    ok_msg, err_msg = f'Connected to {name}', f'Failed to connect to {name}'\n"
        "elif kind == 'unpair':\n"
        "    r = subprocess.run(['bluetoothctl', 'remove', mac], capture_output=True, text=True)\n"
        "    ok_msg, err_msg = f'Unpaired {name}', f'Failed to unpair {name}'\n"
        "else:\n"
        "    subprocess.run(['bluetoothctl', 'pair', mac], capture_output=True, text=True)\n"
        "    subprocess.run(['bluetoothctl', 'trust', mac], capture_output=True, text=True)\n"
        "    r = subprocess.run(['bluetoothctl', 'connect', mac], capture_output=True, text=True)\n"
        "    ok_msg, err_msg = f'Paired & connected to {name}', f'Failed to pair {name}'\n"
        "msg = ok_msg if r.returncode == 0 else (r.stdout.strip() or r.stderr.strip() or err_msg)\n"
        "subprocess.run(['notify-send', 'Bluetooth', msg], check=False)\n"
    )
    subprocess.Popen(
        ["python3", "-c", helper, kind, mac, name],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def parse_info(mac: str) -> dict[str, object]:
    out = run_bt("info", mac).stdout
    name_m = re.search(r"^\s*(?:Alias|Name):\s*(.+)$", out, re.MULTILINE)
    bat_m = re.search(r"Battery Percentage:.*\((\d+)\)", out)
    icon_m = re.search(r"^\s*Icon:\s*(\S+)", out, re.MULTILINE)
    rssi_m = re.search(r"^\s*RSSI:\s*0x[0-9a-fA-F]+\s*\((-?\d+)\)", out, re.MULTILINE)
    if not rssi_m:
        rssi_m = re.search(r"^\s*RSSI:\s*(-?\d+)", out, re.MULTILINE)
    return {
        "name": name_m.group(1).strip() if name_m else mac,
        "connected": "Connected: yes" in out,
        "paired": "Paired: yes" in out,
        "trusted": "Trusted: yes" in out,
        "battery": bat_m.group(1) if bat_m else None,
        "icon": icon_m.group(1) if icon_m else "bluetooth",
        "rssi": rssi_m.group(1) if rssi_m else None,
    }


def print_devices(scan: bool = False) -> None:
    sys.stdout.write("\0prompt\x1fBluetooth\n\0message\x1f\n\0no-custom\x1ftrue\n")

    ctrl = run_bt("show").stdout
    if not ctrl or "No default controller available" in ctrl:
        sys.stdout.write(
            "No Bluetooth controller found\0icon\x1fbluetooth-disabled\x1fnonselectable\x1ftrue\n"
        )
        return

    if "Powered: yes" not in ctrl:
        sys.stdout.write("Turn Bluetooth On\0icon\x1fbluetooth\x1finfo\x1fpower:on\n")
        return

    if scan:
        run_bt("--timeout", "5", "scan", "on", timeout=10)

    sys.stdout.write("Scan for Devices\0icon\x1fview-refresh\x1finfo\x1fscan\n")
    sys.stdout.write("Turn Bluetooth Off\0icon\x1fbluetooth-disabled\x1finfo\x1fpower:off\n")

    raw = run_bt("devices").stdout
    devices: list[tuple[dict[str, object], str]] = []
    for line in raw.splitlines():
        m = re.match(r"^Device\s+([0-9A-Fa-f:]{17})\s+(.+)$", line.strip())
        if not m:
            continue
        mac, dev_name = m.group(1), m.group(2).strip()
        if not dev_name or dev_name.replace("-", ":") == mac:
            continue
        info_d = parse_info(mac)
        devices.append((info_d, mac))

    devices.sort(
        key=lambda item: (
            not bool(item[0]["connected"]),
            not bool(item[0]["paired"]),
            str(item[0]["name"]).lower(),
        )
    )

    for info_d, mac in devices:
        name = str(info_d["name"])
        bat = info_d["battery"]
        bat_suffix = f" ({bat}%)" if bat else ""
        icon = str(info_d["icon"])
        if info_d["connected"]:
            label = f"{name}{bat_suffix} (Connected)"
            active_flag = "\x1factive\x1ftrue"
        elif info_d["paired"]:
            label = name
            active_flag = ""
        else:
            label = f"{name} (New)"
            active_flag = ""
        sys.stdout.write(f"{label}\0icon\x1f{icon}\x1finfo\x1fmenu:{mac}{active_flag}\n")


def print_device_menu(mac: str) -> None:
    d = parse_info(mac)
    name = str(d["name"])
    connected = bool(d["connected"])
    paired = bool(d["paired"])
    trusted = bool(d["trusted"])
    bat = d["battery"]
    rssi = d["rssi"]
    icon = str(d["icon"])

    details = ["Connected" if connected else ("Paired" if paired else "Not paired")]
    if bat:
        details.append(f"Battery: {bat}%")
    if trusted:
        details.append("Trusted")
    if rssi:
        details.append(f"RSSI: {rssi} dBm")
    details.append(mac)

    sys.stdout.write(f"\0prompt\x1f{name}\n")
    sys.stdout.write(f"\0message\x1f{name} — {' · '.join(details)}\n")
    sys.stdout.write("\0no-custom\x1ftrue\n")

    if connected:
        sys.stdout.write(f"Disconnect\0icon\x1fbluetooth-disabled\x1finfo\x1fdisconnect:{mac}:{name}\n")
    elif paired:
        sys.stdout.write(f"Connect\0icon\x1f{icon}\x1finfo\x1fconnect:{mac}:{name}\n")
    else:
        sys.stdout.write(f"Pair & Connect\0icon\x1f{icon}\x1finfo\x1fpair:{mac}:{name}\n")

    if paired:
        if trusted:
            sys.stdout.write(f"Untrust Device\0icon\x1fsecurity-low\x1finfo\x1funtrust:{mac}\n")
        else:
            sys.stdout.write(f"Trust Device\0icon\x1fsecurity-high\x1finfo\x1ftrust:{mac}\n")
        sys.stdout.write(f"Unpair (Remove)\0icon\x1fedit-delete\x1finfo\x1funpair:{mac}:{name}\n")

    sys.stdout.write("Back\0icon\x1fgo-previous\x1finfo\x1fback\n")


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "")

    if retv == "1" and info:
        if info == "back":
            print_devices()
        elif info == "power:on":
            subprocess.run(["rfkill", "unblock", "bluetooth"], check=False)
            run_bt("power", "on")
            print_devices()
        elif info == "power:off":
            run_bt("power", "off")
        elif info == "scan":
            print_devices(scan=True)
        elif info.startswith("menu:"):
            mac = info.split(":", 1)[1]
            print_device_menu(mac)
        elif info.startswith("trust:"):
            mac = info.split(":", 1)[1]
            run_bt("trust", mac)
            print_device_menu(mac)
        elif info.startswith("untrust:"):
            mac = info.split(":", 1)[1]
            run_bt("untrust", mac)
            print_device_menu(mac)
        elif info.startswith(("disconnect:", "connect:", "pair:", "unpair:")):
            kind, mac, name = info.split(":", 2)
            spawn_action(kind, mac, name)
        return 0

    print_devices()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
