"""Keyboard light and shortcut table for the Omarchy plugin.

Reads commands on stdin: "binds", and "light MODE SPEED LEVEL RRGGBB...".
Keyboards are described by the JSON files in keyboards/ and in the user's
~/.config/omarchy/backlight/, which are read first.
Prints the state as one JSON line whenever it changes.
"""

import fcntl
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

FOLDERS = (Path.home() / ".config/omarchy/backlight", Path(__file__).with_name("keyboards"))
LEVELS = 10
KEYCODES = {code: key for code, key in enumerate("1234567890", 10)} | {20: "MINUS", 21: "EQUAL", 49: "GRAVE"}
KINDS = (
    ("edit", r"copy|paste|\bcut\b|select all|clipboard|undo|redo|^save$|close tab|of line|\bword\b|preferences|emojis"),
    ("window", r"window|workspace|split|full ?screen|full width|desktop"),
    ("media", r"volume|mute|track|\bplay$|pause|media|audio|dictation|screenshot|screenrecord|color picker|ocr|capture|omasnap|snipdeck"),
    ("system", r"menu|keybindings|\bbar\b|background|theme|notification|locking|lock system|display|monitor|bluetooth|network"
               r"|power|battery|weather|show time|clock|reminder|zoom|hardware|activity|language|quake"),
)


def load(path):
    keyboard = json.loads(path.read_text())
    if not re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{4}", keyboard["id"]):
        raise ValueError("id must look like 1462:1563")
    if not re.fullmatch(r"[0-9a-f]{2}", keyboard["interface"]):
        raise ValueError("interface must look like 00")
    if not 1 <= keyboard["size"] <= 4096:
        raise ValueError("size must be from 1 to 4096")
    if not {"off", "steady"} <= keyboard["modes"].keys():
        raise ValueError("modes needs off and steady")
    for mode in keyboard["modes"]:
        for speed in range(len(keyboard["speeds"])):
            packet(keyboard, mode, speed, LEVELS, [b"\xff\xff\xff"] * keyboard["maxColors"])
    return keyboard


def packet(keyboard, mode, speed, level, colours):
    if not 0 <= level <= LEVELS or not colours:
        raise ValueError("light setting out of range")
    colours = colours[:keyboard["maxColors"]]
    values = {
        "mode": [keyboard["modes"][mode]],
        "speed": [keyboard["speeds"][speed]],
        "level": [round(level * keyboard["maxLevel"] / LEVELS)],
        "count": [len(colours)],
        "colors": b"".join(colours),
    }
    report = b"".join(bytes(values[part]) if part in values else bytes.fromhex(part) for part in keyboard["report"])
    if len(report) > keyboard["size"]:
        raise ValueError("report is longer than size")
    return report.ljust(keyboard["size"], b"\0")


def devices(root=Path("/sys/class/hidraw")):
    found = {}
    for node in sorted(root.glob("hidraw*")):
        try:
            match = re.search(r"^HID_ID=\w+:0000(\w{4}):0000(\w{4})$", (node / "device/uevent").read_text(), re.MULTILINE)
            interface = ((node / "device").resolve().parent / "bInterfaceNumber").read_text().strip()
        except FileNotFoundError:
            continue
        if match:
            found.setdefault((":".join(match.groups()).lower(), interface), Path("/dev") / node.name)
    return found


def find(folders, connected):
    error = "missing"
    for folder in folders:
        for path in sorted(folder.glob("*.json")):
            try:
                keyboard = load(path)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as problem:
                print(f"backlight: {path.name}: {problem!r}", file=sys.stderr)
                error = "file"
                continue
            if path := connected.get((keyboard["id"], keyboard["interface"])):
                return keyboard, path, ""
    return None, None, error


def send(path, report):
    try:
        with path.open("r+b", buffering=0) as device:
            fcntl.ioctl(device, 0xC0004806 | len(report) << 16, report)
    except PermissionError:
        return "denied"
    except FileNotFoundError:
        return "missing"
    except OSError as error:
        print("backlight:", error, file=sys.stderr)
        return "failed"
    return ""


def kind(key, description):
    if key.isdigit():
        return "number"
    return next((name for name, pattern in KINDS if re.search(pattern, description, re.IGNORECASE)), "app")


def shortcuts(binds):
    table = {}
    for bind in binds:
        key = bind["key"].upper() or KEYCODES.get(bind["keycode"], "")
        description = bind["description"]
        if not key or not description or bind["submap"] or bind["release"] or key.startswith(("XF86", "MOUSE")):
            continue
        keys = table.setdefault(str(bind["modmask"]), {"keys": {}})["keys"]
        keys.setdefault(key, [kind(key, description), description])
    for entry in table.values():
        entry["main"] = Counter(name for name, _ in entry["keys"].values()).most_common(1)[0][0]
    return table


def main():
    state = {"error": "", "modes": [], "shortcuts": {}}
    shown = sent = None
    for line in sys.stdin:
        match line.split():
            case ["binds"]:
                output = subprocess.run(["hyprctl", "-j", "binds"], capture_output=True, text=True, timeout=5, check=True)
                state["shortcuts"] = shortcuts(json.loads(output.stdout))
            case ["light", mode, speed, level, *colours]:
                keyboard, path, state["error"] = find(FOLDERS, devices())
                state["modes"] = list(keyboard["modes"]) if keyboard else []
                if keyboard and mode in keyboard["modes"]:
                    report = packet(keyboard, mode, int(speed), int(level), [bytes.fromhex(colour) for colour in colours])
                    if report != sent:
                        state["error"] = send(path, report)
                        sent = None if state["error"] else report
        current = json.dumps(state)
        if current != shown:
            print(current, flush=True)
            shown = current


if __name__ == "__main__":
    main()
