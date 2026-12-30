"""Keyboard light and shortcut table for the Omarchy plugin.

Reads commands on stdin: "binds", and "light EFFECT SPEED LEVEL RRGGBB...".
Prints the state as one JSON line whenever it changes.
"""

import fcntl
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HID_ID = "HID_ID=0003:00001462:00001563"
HIDIOCSFEATURE_64 = 0xC0404806
MAX_COLOURS = 7
KEYCODES = {code: key for code, key in enumerate("1234567890", 10)} | {20: "MINUS", 21: "EQUAL", 49: "GRAVE"}
KINDS = (
    ("edit", r"copy|paste|\bcut\b|select all|clipboard|undo|redo|^save$|close tab|of line|\bword\b|preferences|emojis"),
    ("window", r"window|workspace|split|full ?screen|full width|desktop"),
    ("media", r"volume|mute|track|\bplay$|pause|media|audio|dictation|screenshot|screenrecord|color picker|ocr|capture|omasnap|snipdeck"),
    ("system", r"menu|keybindings|\bbar\b|background|theme|notification|locking|lock system|display|monitor|bluetooth|network"
               r"|power|battery|weather|show time|clock|reminder|zoom|hardware|activity|language|quake"),
)


def packet(effect, speed, level, colours):
    if not (0 <= effect <= 6 and 0 <= speed <= 2 and 0 <= level <= 10 and 1 <= len(colours) <= MAX_COLOURS):
        raise ValueError("light setting out of range")
    return (bytes([2, 0, effect, speed, level, len(colours)]) + b"".join(colours)).ljust(64, b"\0")


def controller():
    for node in Path("/sys/class/hidraw").glob("hidraw*"):
        try:
            if HID_ID in (node / "device/uevent").read_text().splitlines():
                return Path("/dev") / node.name
        except FileNotFoundError:
            continue
    return None


def send(report):
    path = controller()
    if path is None:
        return "missing"
    try:
        with path.open("r+b", buffering=0) as device:
            fcntl.ioctl(device, HIDIOCSFEATURE_64, report)
    except PermissionError:
        return "denied"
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
    state = {"error": "", "shortcuts": {}}
    shown = sent = None
    for line in sys.stdin:
        match line.split():
            case ["binds"]:
                output = subprocess.run(["hyprctl", "-j", "binds"], capture_output=True, text=True, timeout=5, check=True)
                state["shortcuts"] = shortcuts(json.loads(output.stdout))
            case ["light", effect, speed, level, *colours]:
                report = packet(int(effect), int(speed), int(level), [bytes.fromhex(colour) for colour in colours])
                if report != sent:
                    state["error"] = send(report)
                    sent = None if state["error"] else report
        current = json.dumps(state)
        if current != shown:
            print(current, flush=True)
            shown = current


if __name__ == "__main__":
    main()
