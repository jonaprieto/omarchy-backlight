import tempfile
import unittest
import unittest.mock
from pathlib import Path

import backlight

SHIPPED = Path(__file__).with_name("keyboards")
MSI = backlight.load(SHIPPED / "msi-ms-1563.json")
OTHER = {"name": "Other", "id": "1234:abcd", "interface": "01", "size": 9, "report": ["cc", "level", "mode", "colors"], "modes": {"off": 0, "steady": 9},
         "speeds": [0, 0], "maxLevel": 255, "maxColors": 1}


def bind(modmask, key, description, keycode=0, submap="", release=False):
    return {"modmask": modmask, "key": key, "keycode": keycode, "description": description, "submap": submap, "release": release}


class PacketTest(unittest.TestCase):
    def test_matches_the_report_seen_working(self):
        report = backlight.packet(MSI, "steady", 0, 10, [bytes.fromhex("00ff00")])
        self.assertEqual(report[:9], bytes([2, 0, 1, 0, 10, 1, 0, 255, 0]))
        self.assertEqual(len(report), 64)

    def test_follows_another_keyboard_file(self):
        report = backlight.packet(OTHER, "steady", 0, 10, [b"\1\2\3", b"\4\5\6"])
        self.assertEqual(report, bytes([0xCC, 255, 9, 1, 2, 3, 0, 0, 0]))

    def test_rejects_out_of_range(self):
        for level, colours in ((11, [b"\0\0\0"]), (-1, [b"\0\0\0"]), (1, [])):
            with self.assertRaises(ValueError):
                backlight.packet(MSI, "steady", 0, level, colours)


class KeyboardFileTest(unittest.TestCase):
    def test_every_shipped_file_loads(self):
        for path in SHIPPED.glob("*.json"):
            with self.subTest(path.name):
                backlight.load(path)

    def find(self, text, connected):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "mine.json").write_text(text)
            return backlight.find((Path(folder), SHIPPED), connected)

    def test_user_file_comes_first(self):
        mine = backlight.json.dumps(MSI | {"name": "Mine"})
        keyboard, path, error = self.find(mine, {("1462:1563", "00"): "device"})
        self.assertEqual((keyboard["name"], path, error), ("Mine", "device", ""))

    def test_bad_file_is_reported_and_does_not_block_a_good_one(self):
        for text in ("{", "[]", "{}", backlight.json.dumps(MSI | {"size": 4}), backlight.json.dumps(MSI | {"report": ["zz"]}),
                     backlight.json.dumps(MSI | {"modes": {"steady": 1}}), backlight.json.dumps(MSI | {"maxLevel": 300}), backlight.json.dumps(MSI | {"id": "1563"}), backlight.json.dumps(MSI | {"interface": "0"})):
            with self.subTest(text), unittest.mock.patch("sys.stderr"):
                self.assertEqual(self.find(text, {})[2], "file")
                self.assertEqual(self.find(text, {("1462:1563", "00"): "device"})[0], MSI)

    def test_no_supported_keyboard(self):
        self.assertEqual(self.find(backlight.json.dumps(OTHER), {("1234:abcd", "00"): "device"}), (None, None, "missing"))


class DevicesTest(unittest.TestCase):
    def test_tells_the_interfaces_of_one_keyboard_apart(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for number in ("00", "01"):
                device = root / f"usb/{number}/hid"
                device.mkdir(parents=True)
                (device / "uevent").write_text("HID_ID=0003:00001234:0000ABCD\n")
                (device.parent / "bInterfaceNumber").write_text(number + "\n")
                node = root / f"class/hidraw{int(number)}"
                node.mkdir(parents=True)
                (node / "device").symlink_to(device)
            self.assertEqual(backlight.devices(root / "class"),
                             {("1234:abcd", "00"): Path("/dev/hidraw0"), ("1234:abcd", "01"): Path("/dev/hidraw1")})


class ShortcutsTest(unittest.TestCase):
    def test_groups_by_modifiers_and_kind(self):
        table = backlight.shortcuts([
            bind(64, "", "Switch to workspace 1", keycode=10),
            bind(64, "comma", "Preferences"),
            bind(64, "TAB", "Next window"),
            bind(64, "TAB", "Raise window"),
            bind(64, "L", "Cycle workspace layout"),
            bind(65, "O", "Obsidian"),
            bind(68, "L", "Lock system"),
            bind(76, "DELETE", "Toggle laptop display"),
        ])
        self.assertEqual(table["64"]["keys"]["1"][0], "number")
        self.assertEqual(table["64"]["keys"]["COMMA"][0], "edit")
        self.assertEqual(table["64"]["keys"]["TAB"], ["window", "Next window"])
        self.assertEqual(table["64"]["main"], "window")
        self.assertEqual(table["65"]["main"], "app")
        self.assertEqual(table["68"]["main"], "system")
        self.assertEqual(table["76"]["main"], "system")

    def test_skips_what_the_map_cannot_show(self):
        self.assertEqual(backlight.shortcuts([
            bind(64, "", "", keycode=191),
            bind(64, "mouse:272", "Move window"),
            bind(0, "XF86AudioMute", "Mute"),
            bind(8, "Alt_R", "Stop dictation", release=True),
            bind(0, "X", "Inside a submap", submap="resize"),
        ]), {})


if __name__ == "__main__":
    unittest.main()
