#!/usr/bin/python3
"""Rofi script mode: cliphist clipboard manager with image thumbnails, pinning, and item submenu."""

import hashlib
import io
import json
import os
import re
import subprocess
import sys

THUMB_DIR = os.path.join(
    os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")),
    "rofi-cliphist",
)
PIN_DIR = os.path.join(
    os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")),
    "rofi-clipboard",
)
PIN_ITEMS_DIR = os.path.join(PIN_DIR, "items")
PINS_FILE = os.path.join(PIN_DIR, "pins.json")

IMAGE_FMTS = {"png", "jpg", "jpeg", "webp", "gif", "bmp"}
BINARY_RE = re.compile(r"^\[\[\s*binary data\s+(.+?)\s+([a-zA-Z0-9]+)(?:\s+(\d+x\d+))?\s*\]\]$")


def load_pins() -> list[dict[str, str]]:
    try:
        with open(PINS_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list):
            return [p for p in data if isinstance(p, dict) and p.get("pin_id")]
    except (FileNotFoundError, ValueError, OSError):
        pass
    return []


def save_pins(pins: list[dict[str, str]]) -> None:
    os.makedirs(PIN_ITEMS_DIR, exist_ok=True)
    tmp = f"{PINS_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(pins, fh, indent=2)
    os.replace(tmp, PINS_FILE)


def cliphist_list() -> list[tuple[str, str]]:
    try:
        out = subprocess.check_output(["cliphist", "list"], stderr=subprocess.DEVNULL, text=True)
    except Exception:
        return []
    items: list[tuple[str, str]] = []
    for line in out.splitlines():
        if "\t" not in line:
            continue
        cid, preview = line.split("\t", 1)
        cid = cid.strip()
        if cid:
            items.append((cid, preview))
    return items


def cliphist_decode_bytes(cid: str) -> bytes:
    res = subprocess.run(
        ["cliphist", "decode"],
        input=f"{cid}\t\n".encode("utf-8"),
        capture_output=True,
        check=False,
    )
    return res.stdout


def parse_binary_image(preview: str) -> tuple[str, str, str] | None:
    m = BINARY_RE.match(preview.strip())
    if not m:
        return None
    size_str, fmt, dims = m.group(1), m.group(2).lower(), m.group(3) or ""
    if fmt not in IMAGE_FMTS:
        return None
    return size_str, fmt, dims


def make_thumb_from_bytes(raw: bytes, dst_path: str) -> bool:
    try:
        from PIL import Image

        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        with Image.open(io.BytesIO(raw)) as im:
            im.thumbnail((128, 128))
            im.save(dst_path, "PNG")
        return True
    except Exception:
        return False


def get_clip_thumb(cid: str) -> str:
    dst = os.path.join(THUMB_DIR, f"{cid}.png")
    if os.path.exists(dst):
        return dst
    raw = cliphist_decode_bytes(cid)
    if raw and make_thumb_from_bytes(raw, dst):
        return dst
    return "image-x-generic"


def prune_stale_thumbs(valid_ids: set[str]) -> None:
    if not os.path.isdir(THUMB_DIR):
        return
    try:
        for fname in os.listdir(THUMB_DIR):
            if fname.endswith(".png") and fname[:-4] not in valid_ids:
                os.remove(os.path.join(THUMB_DIR, fname))
    except OSError:
        pass


def copy_bytes_to_clipboard(raw: bytes, mime: str | None = None) -> None:
    cmd = ["wl-copy"]
    if mime:
        cmd.extend(["--type", mime])
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    if proc.stdin is not None:
        try:
            proc.stdin.write(raw)
            proc.stdin.close()
            proc.wait(timeout=1)
        except (OSError, subprocess.TimeoutExpired):
            pass


def format_clip_label(preview: str) -> tuple[str, bool, str, str]:
    img = parse_binary_image(preview)
    if img:
        size_str, fmt, dims = img
        dim_part = f" {dims}" if dims else ""
        mime = f"image/{'jpeg' if fmt == 'jpg' else fmt}"
        return f"Image · {fmt.upper()}{dim_part} ({size_str})", True, mime, preview
    clean = " ".join(preview.split())
    return clean, False, "text/plain", clean


def print_main() -> None:
    sys.stdout.write("\0prompt\x1fClipboard\n\0message\x1f\n\0no-custom\x1ftrue\n\0keep-selection\x1ffalse\n")

    pins = load_pins()
    history = cliphist_list()

    if not pins and not history:
        sys.stdout.write("Clipboard is empty\0icon\x1fedit-paste\x1fnonselectable\x1ftrue\n")
        return

    valid_img_ids: set[str] = set()
    active_indices: list[str] = []
    rows: list[str] = []

    for idx, pin in enumerate(pins):
        active_indices.append(str(idx))
        preview = pin.get("preview", "Pinned item")
        thumb = pin.get("thumb", "")
        icon = thumb if (thumb and os.path.exists(thumb)) else (
            "image-x-generic" if pin.get("kind") == "image" else "bookmark-new"
        )
        rows.append(f"Pinned · {preview}\0icon\x1f{icon}\x1finfo\x1fmenu:pin:{pin['pin_id']}\n")

    for cid, preview in history[:250]:
        label, is_img, _, _ = format_clip_label(preview)
        if is_img:
            valid_img_ids.add(cid)
            icon = get_clip_thumb(cid)
        else:
            icon = "edit-paste"
        rows.append(f"{label}\0icon\x1f{icon}\x1finfo\x1fmenu:clip:{cid}\n")

    prune_stale_thumbs(valid_img_ids)

    if active_indices:
        sys.stdout.write(f"\0active\x1f{','.join(active_indices)}\n")
    else:
        sys.stdout.write("\0active\x1f\n")

    for row in rows:
        sys.stdout.write(row)

    if history:
        sys.stdout.write("Clear Unpinned History\0icon\x1fedit-clear-history\x1finfo\x1faction:wipe\n")


def find_clip(cid: str) -> tuple[str, str] | None:
    for item_id, preview in cliphist_list():
        if item_id == cid:
            return item_id, preview
    return None


def find_pin(pin_id: str) -> dict[str, str] | None:
    for pin in load_pins():
        if pin.get("pin_id") == pin_id:
            return pin
    return None


def print_item_menu(kind: str, item_id: str) -> None:
    sys.stdout.write("\0keep-selection\x1ffalse\n\0active\x1f\n\0no-custom\x1ftrue\n")

    if kind == "pin":
        pin = find_pin(item_id)
        if not pin:
            print_main()
            return
        preview = pin.get("preview", "Pinned item")
        thumb = pin.get("thumb", "")
        copy_icon = thumb if (thumb and os.path.exists(thumb)) else "edit-copy"
        short_msg = preview if len(preview) <= 68 else f"{preview[:65]}..."
        sys.stdout.write("\0prompt\x1fPinned Item\n")
        sys.stdout.write(f"\0message\x1fPinned · {short_msg}\n")
        sys.stdout.write(f"Copy to Clipboard\0icon\x1f{copy_icon}\x1finfo\x1faction:copy:pin:{item_id}\n")
        sys.stdout.write(f"Unpin Item\0icon\x1fbookmark-remove\x1finfo\x1faction:unpin:{item_id}\n")
        sys.stdout.write("Back\0icon\x1fgo-previous\x1finfo\x1fback\n")
        return

    entry = find_clip(item_id)
    if not entry:
        print_main()
        return
    cid, preview = entry
    label, is_img, _, _ = format_clip_label(preview)
    copy_icon = get_clip_thumb(cid) if is_img else "edit-copy"
    short_msg = label if len(label) <= 74 else f"{label[:71]}..."

    sys.stdout.write("\0prompt\x1fClipboard Item\n")
    sys.stdout.write(f"\0message\x1f{short_msg}\n")
    sys.stdout.write(f"Copy to Clipboard\0icon\x1f{copy_icon}\x1finfo\x1faction:copy:clip:{cid}\n")
    sys.stdout.write(f"Pin Item\0icon\x1fbookmark-new\x1finfo\x1faction:pin:{cid}\n")
    sys.stdout.write(f"Delete Item\0icon\x1fedit-delete\x1finfo\x1faction:delete:{cid}\n")
    sys.stdout.write("Back\0icon\x1fgo-previous\x1finfo\x1fback\n")


def pin_clip(cid: str) -> None:
    entry = find_clip(cid)
    if not entry:
        return
    _, preview = entry
    raw = cliphist_decode_bytes(cid)
    if not raw:
        return

    digest = hashlib.sha1(raw).hexdigest()[:16]
    pins = load_pins()
    if any(p.get("pin_id") == digest for p in pins):
        return

    os.makedirs(PIN_ITEMS_DIR, exist_ok=True)
    data_file = os.path.join(PIN_ITEMS_DIR, f"{digest}.bin")
    with open(data_file, "wb") as fh:
        fh.write(raw)

    label, is_img, mime, _ = format_clip_label(preview)
    thumb_path = ""
    if is_img:
        dst_thumb = os.path.join(PIN_ITEMS_DIR, f"{digest}.png")
        if make_thumb_from_bytes(raw, dst_thumb):
            thumb_path = dst_thumb

    pins.insert(
        0,
        {
            "pin_id": digest,
            "kind": "image" if is_img else "text",
            "mime": mime,
            "preview": label[:100],
            "file": data_file,
            "thumb": thumb_path,
        },
    )
    save_pins(pins)


def unpin_item(pin_id: str) -> None:
    pins = load_pins()
    kept: list[dict[str, str]] = []
    for p in pins:
        if p.get("pin_id") == pin_id:
            for k in ("file", "thumb"):
                path = p.get(k, "")
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except OSError:
                        pass
        else:
            kept.append(p)
    save_pins(kept)


def delete_clip(cid: str) -> None:
    entry = find_clip(cid)
    if not entry:
        return
    _, preview = entry
    subprocess.run(
        ["cliphist", "delete"],
        input=f"{cid}\t{preview}\n".encode("utf-8"),
        check=False,
    )
    thumb = os.path.join(THUMB_DIR, f"{cid}.png")
    if os.path.exists(thumb):
        try:
            os.remove(thumb)
        except OSError:
            pass


def main() -> int:
    retv = os.environ.get("ROFI_RETV", "0")
    info = os.environ.get("ROFI_INFO", "")

    if retv == "1" and info:
        if info == "back":
            print_main()
        elif info.startswith("menu:"):
            _, kind, item_id = info.split(":", 2)
            print_item_menu(kind, item_id)
        elif info.startswith("action:copy:"):
            _, _, kind, item_id = info.split(":", 3)
            if kind == "pin":
                pin = find_pin(item_id)
                if pin and os.path.exists(pin.get("file", "")):
                    with open(pin["file"], "rb") as fh:
                        raw = fh.read()
                    mime = pin.get("mime") if pin.get("kind") == "image" else None
                    copy_bytes_to_clipboard(raw, mime=mime)
            else:
                entry = find_clip(item_id)
                raw = cliphist_decode_bytes(item_id)
                mime = None
                if entry:
                    _, is_img, img_mime, _ = format_clip_label(entry[1])
                    if is_img:
                        mime = img_mime
                if raw:
                    copy_bytes_to_clipboard(raw, mime=mime)
        elif info.startswith("action:pin:"):
            cid = info.split(":", 2)[2]
            pin_clip(cid)
            print_main()
        elif info.startswith("action:unpin:"):
            pin_id = info.split(":", 2)[2]
            unpin_item(pin_id)
            print_main()
        elif info.startswith("action:delete:"):
            cid = info.split(":", 2)[2]
            delete_clip(cid)
            print_main()
        elif info == "action:wipe":
            subprocess.run(["cliphist", "wipe"], check=False)
            prune_stale_thumbs(set())
            print_main()
        return 0

    print_main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
