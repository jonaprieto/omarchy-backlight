import unittest

import backlight


def bind(modmask, key, description, keycode=0, submap="", release=False):
    return {"modmask": modmask, "key": key, "keycode": keycode, "description": description, "submap": submap, "release": release}


class PacketTest(unittest.TestCase):
    def test_matches_the_report_seen_working(self):
        report = backlight.packet(1, 0, 10, [bytes.fromhex("00ff00")])
        self.assertEqual(report[:9], bytes([2, 0, 1, 0, 10, 1, 0, 255, 0]))
        self.assertEqual(len(report), 64)

    def test_rejects_out_of_range(self):
        for effect, speed, level, count in ((7, 0, 1, 1), (1, 3, 1, 1), (1, 0, 11, 1), (1, 0, 1, 0), (1, 0, 1, 8)):
            with self.assertRaises(ValueError):
                backlight.packet(effect, speed, level, [b"\0\0\0"] * count)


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
