#!/usr/bin/python3
"""Rofi script mode: Night Light control tab."""

import importlib.machinery
import importlib.util
import os
import subprocess
import sys

BACKEND_PATH = "/home/shido/.local/bin/display-control"
_loader = importlib.machinery.SourceFileLoader("display_control", BACKEND_PATH)
_spec = importlib.util.spec_from_loader("display_control", _loader)
assert _spec is not None
dc = importlib.util.module_from_spec(_spec)
_loader.exec_module(dc)

TEMP_PRESETS = [
    (2700, "Candle"),
    (3400, "Warm"),
    (4000, "Balanced"),
    (4500, "Mild"),
    (5200, "Subtle"),
]

TIME_PRESETS = [
    ("18:00", "06:00"),
    ("19:00", "06:00"),
    ("20:00", "06:00"),
    ("21:00", "07:00"),
]


def meter(ratio: float, width: int = 16) -> str:
    clamped = max(0.0, min(1.0, ratio))
    filled = round(clamped * width)
    return "━" * filled + "─" * (width - filled)


def write_header(state: dict[str, object], keep_selection: bool = False) -> None:
    temp = int(state["temp"])
    warmth = (dc.MAX_TEMP - temp) / (dc.MAX_TEMP - dc.MIN_TEMP)
    sys.stdout.write("\0prompt\x1fNight Light\n")
    sys.stdout.write(f"\0message\x1f{dc.describe_mode(state)}   {meter(warmth)}\n")
    sys.stdout.write("\0no-custom\x1ftrue\n")
    if keep_selection:
        sys.stdout.write("\0keep-selection\x1ftrue\n")
    else:
        sys.stdout.write("\0keep-selection\x1ffalse\n")


def print_main(keep_selection: bool = False) -> None:
    state = dc.load_state()
    write_header(state, keep_selection=keep_selection)
    mode = str(state["mode"])
    city = str(state.get("city", "")).strip() or "System"
    gmt = str(state.get("gmt", "")).strip()
    loc_text = f"{city} ({gmt})" if gmt else city
    sunset = str(state.get("sunset", "18:00"))
    sunrise = str(state.get("sunrise", "06:00"))

    if mode != "off":
        sys.stdout.write("Turn Night Light Off\0icon\x1fweather-clear-night\x1finfo\x1ftoggle\x1factive\x1ftrue\n")
    else:
        sys.stdout.write("Turn Night Light On\0icon\x1fweather-clear-night\x1finfo\x1ftoggle\n")

    sys.stdout.write("Warmer (-250K)\0icon\x1flist-remove\x1finfo\x1ftemp:-250\n")
    sys.stdout.write("Cooler (+250K)\0icon\x1flist-add\x1finfo\x1ftemp:+250\n")
    sys.stdout.write("Intensity Presets...\0icon\x1fbrightnesssettings\x1finfo\x1fmenu:presets\n")

    on_active = "\x1factive\x1ftrue" if mode == "on" else ""
    auto_active = "\x1factive\x1ftrue" if mode == "auto" else ""
    sched_active = "\x1factive\x1ftrue" if mode == "schedule" else ""

    sys.stdout.write(f"Mode: Always On\0icon\x1fweather-clear-night\x1finfo\x1fmode:on{on_active}\n")
    sys.stdout.write(f"Mode: Auto (Sunset & Dawn)\0icon\x1fautomated-tasks\x1finfo\x1fmode:auto{auto_active}\n")
    sys.stdout.write(f"Mode: Custom Time ({sunset}–{sunrise})...\0icon\x1fclock\x1finfo\x1fmenu:time{sched_active}\n")
    sys.stdout.write(f"Location: {loc_text}\0icon\x1fmark-location\x1finfo\x1fmenu:location\n")


def print_presets_menu(keep_selection: bool = False) -> None:
    state = dc.load_state()
    write_header(state, keep_selection=keep_selection)
    cur = int(state["temp"])

    sys.stdout.write("Back\0icon\x1fgo-previous\x1finfo\x1fback\n")
    for temp, label in TEMP_PRESETS:
        active = "\x1factive\x1ftrue" if cur == temp else ""
        sys.stdout.write(
            f"{temp}K  ({label})\0icon\x1fweather-clear-night\x1finfo\x1ftemp-set:{temp}{active}\n"
        )


def print_location_menu() -> None:
    state = dc.load_state()
    write_header(state, keep_selection=False)
    cur_tz = str(state.get("tz", ""))
    sys_entry = dc.system_timezone_entry()

    sys.stdout.write("Back\0icon\x1fgo-previous\x1finfo\x1fback\n")
    if sys_entry:
        active = "\x1factive\x1ftrue" if cur_tz == sys_entry["tz"] else ""
        sys.stdout.write(
            f"System Timezone: {sys_entry['city']} ({sys_entry['gmt']})\0icon\x1fstock_timezone\x1finfo\x1ftz:{sys_entry['tz']}{active}\n"
        )

    for entry in sorted(dc.list_timezones(), key=lambda e: e["city"].lower()):
        tz_name = entry["tz"]
        city = entry["city"]
        gmt = entry["gmt"]
        extra = f" · {entry['comment']}" if entry["comment"] else ""
        active = "\x1factive\x1ftrue" if tz_name == cur_tz else ""
        sys.stdout.write(
            f"{city}  ({gmt} · {tz_name}{extra})\0icon\x1fmark-location\x1finfo\x1ftz:{tz_name}{active}\n"
        )


def print_time_menu(keep_selection: bool = False) -> None:
    state = dc.load_state()
    write_header(state, keep_selection=keep_selection)
    mode = str(state["mode"])
    cur_s = str(state.get("sunset", "18:00"))
    cur_r = str(state.get("sunrise", "06:00"))

    sys.stdout.write("Back\0icon\x1fgo-previous\x1finfo\x1fback\n")
    enable_active = "\x1factive\x1ftrue" if mode == "schedule" else ""
    sys.stdout.write(
        f"Use Specific Time ({cur_s}–{cur_r})\0icon\x1fclock\x1finfo\x1fmode:schedule-sub{enable_active}\n"
    )
    for sunset, sunrise in TIME_PRESETS:
        active = "\x1factive\x1ftrue" if (mode == "schedule" and sunset == cur_s and sunrise == cur_r) else ""
        sys.stdout.write(
            f"{sunset} to {sunrise}\0icon\x1fclock\x1finfo\x1fsched:{sunset}:{sunrise}{active}\n"
        )
    sys.stdout.write("Enter Custom (Sunset, Sunrise)...\0icon\x1fclock\x1finfo\x1fprompt:schedule\n")


def spawn_schedule_prompt() -> None:
    helper = (
        "import re, subprocess, time\n"
        "for _ in range(30):\n"
        "    if subprocess.run(['pgrep', '-x', 'rofi'], capture_output=True).returncode != 0:\n"
        "        break\n"
        "    time.sleep(0.03)\n"
        "p = subprocess.run([\n"
        "    'rofi', '-dmenu', '-no-show-icons',\n"
        "    '-mesg', 'Enter Sunset, Sunrise in 24h HH:MM (e.g. 18:30, 06:00)',\n"
        "    '-theme-str', 'listview { lines: 0; } mode-switcher { enabled: false; }'\n"
        "], capture_output=True, text=True)\n"
        "raw = p.stdout.strip()\n"
        "if p.returncode == 0 and raw:\n"
        "    parts = [x.strip() for x in re.split(r'[,\\s]+', raw) if x.strip()]\n"
        "    if len(parts) == 2:\n"
        "        subprocess.run(['python3', '/home/shido/.local/bin/display-control', 'nightlight-schedule', parts[0], parts[1]])\n"
        "    else:\n"
        "        subprocess.run(['notify-send', 'Night Light', f'Invalid time: {raw}'])\n"
        "subprocess.Popen([\n"
        "    'rofi', '-show', 'Night Light',\n"
        "    '-modes', 'Brightness:python3 /home/shido/.config/rofi/scripts/brightness.py,Night Light:python3 /home/shido/.config/rofi/scripts/nightlight.py',\n"
        "    '-theme-str', 'listview { lines: 8; }'\n"
        "], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)\n"
    )
    subprocess.Popen(
        ["python3", "-c", helper],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "")

    if retv == "1" and info:
        if info == "back":
            print_main(keep_selection=False)
        elif info == "toggle":
            dc.main(["nightlight-toggle"])
            print_main(keep_selection=True)
        elif info.startswith("temp:"):
            dc.main(["nightlight-temp-delta", info.split(":", 1)[1]])
            print_main(keep_selection=True)
        elif info.startswith("temp-set:"):
            dc.main(["nightlight-temp-set", info.split(":", 1)[1]])
            print_presets_menu(keep_selection=True)
        elif info == "mode:schedule-sub":
            dc.main(["nightlight-mode", "schedule"])
            print_time_menu(keep_selection=True)
        elif info.startswith("mode:"):
            dc.main(["nightlight-mode", info.split(":", 1)[1]])
            print_main(keep_selection=True)
        elif info == "menu:presets":
            print_presets_menu(keep_selection=False)
        elif info == "menu:location":
            print_location_menu()
        elif info == "menu:time":
            print_time_menu(keep_selection=False)
        elif info.startswith("tz:"):
            dc.main(["nightlight-tz", info.split(":", 1)[1]])
            print_main(keep_selection=False)
        elif info.startswith("sched:"):
            _, sunset, sunrise = info.split(":", 2)
            dc.main(["nightlight-schedule", sunset, sunrise])
            print_time_menu(keep_selection=True)
        elif info == "prompt:schedule":
            spawn_schedule_prompt()
        return 0

    print_main(keep_selection=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
