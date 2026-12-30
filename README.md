# Omarchy Backlight

[![Version](https://badgen.net/github/tag/jonaprieto/omarchy-backlight?label=version)](https://github.com/jonaprieto/omarchy-backlight/tags)
[![Omarchy plugin](https://badgen.net/badge/Omarchy/plugin/orange)](https://omarchy.org)
[![Built with QML](https://badgen.net/badge/built%20with/QML/green)](https://doc.qt.io/qt-6/qtqml-index.html)
[![Test](https://github.com/jonaprieto/omarchy-backlight/actions/workflows/test.yml/badge.svg)](https://github.com/jonaprieto/omarchy-backlight/actions/workflows/test.yml)
[![License: MIT](https://badgen.net/badge/license/MIT/blue)](LICENSE)

Set the color, brightness and effect of your keyboard light from the [Omarchy](https://omarchy.org) bar, and see which keys have a shortcut.

<img src="preview.png" alt="The keyboard light settings under the bar, with a map of the keyboard that colors each Super shortcut by type" width="800">

## Will it work on my keyboard?

One light controller is supported so far, the MSI MysticLight MS-1563 found in some MSI laptops. Run this to check for it:

```bash
grep -ls 0003:00001462:00001563 /sys/class/hidraw/*/device/uevent
```

If it prints a path, you have it. If it prints nothing, the shortcut map still works, and you can [add your keyboard](#add-your-keyboard).

## Install

```bash
omarchy plugin add https://github.com/jonaprieto/omarchy-backlight.git --enable
```

Then let your account control the light. This copies a device rule, [`70-mysticlight.rules`](70-mysticlight.rules), into the system. It opens only the part of the keyboard that sets the light:

```bash
sudo install -Dm644 ~/.config/omarchy/plugins/jonaprieto.backlight/70-mysticlight.rules /etc/udev/rules.d/70-mysticlight.rules
sudo udevadm control --reload
sudo udevadm trigger --subsystem-match=hidraw
omarchy restart shell
```

It uses Python 3, which comes with Omarchy.

## Use

- **Left click** the keyboard icon in the bar to open the settings.
- **Right click** it to turn the light on or off.

Choose a brightness, a color and an effect. **Theme** follows the accent color of your Omarchy theme.

The map shows your Hyprland shortcuts. Choose the modifier keys above it, and point at a key to read its full description.

## Keys

This step is optional. It makes the light change color while you hold Super or Alt, to match the most common type of shortcut for the keys you hold. It also adds these keys:

| Key | Action |
| --- | --- |
| Keyboard brightness keys, or Ctrl + screen brightness keys | Change the brightness |
| Keyboard light key, or F8 on the laptop's own keyboard | Turn the light on or off |

F8 then no longer reaches your apps from the laptop's keyboard. Add these lines to the end of `~/.config/hypr/hyprland.lua`, and run `hyprctl reload`:

```lua
local backlight = loadfile(os.getenv("HOME") .. "/.config/omarchy/plugins/jonaprieto.backlight/hypr.lua")
if backlight then backlight() end
```

## Add your keyboard

You can add a keyboard whose light is set by one HID feature report. You need to know its report format, for example from [OpenRGB](https://openrgb.org) or another driver. A wrong report can confuse the keyboard, so do not guess the values.

Most keyboards have several USB interfaces, and one of them sends what you type. Never open that one: any app you run could then read your keys. If the light and the typing share an interface, do not add the keyboard.

1. Find the USB ID of your keyboard with `lsusb`. It looks like `1462:1563`.
2. Copy [`keyboards/msi-ms-1563.json`](keyboards/msi-ms-1563.json) to `~/.config/omarchy/backlight/`, under any name, and change its values:

| Field | Meaning |
| --- | --- |
| `name` | The name of the keyboard |
| `id` | The USB ID, in lowercase |
| `interface` | The two-digit number of the USB interface that sets the light |
| `size` | The length of the report in bytes. The rest is filled with zeros |
| `report` | What the report contains, in order: fixed bytes in hexadecimal, and the words `mode`, `speed`, `level`, `count` and `colors` |
| `modes` | The number your keyboard uses for each mode. `off` and `steady` are required, `breathing` and `cycle` are optional |
| `speeds` | The numbers for slow and normal speed |
| `maxLevel` | The highest brightness |
| `maxColors` | The most colors one report can hold |

3. Copy the device rule from [Install](#install), with your ID in place of `1462` and `1563`, and your interface in place of `00`.
4. Run `omarchy restart shell`.

The settings only show the effects your keyboard has. If the file has a mistake, the settings say so. Run `python3 -B -m unittest` after copying your file into `keyboards/` to check it, and open a pull request to share it.

## Update

```bash
omarchy plugin update jonaprieto.backlight
omarchy restart shell
```

## Remove

Delete the two lines from `~/.config/hypr/hyprland.lua` if you added them, then run:

```bash
omarchy plugin remove jonaprieto.backlight
rm ~/.local/state/omarchy/backlight.json
rm -r ~/.config/omarchy/backlight # only if you added a keyboard
sudo rm /etc/udev/rules.d/70-mysticlight.rules
```

## Languages

English and Spanish. To add another, copy `i18n/en.json` to a file named after its language code and translate the values.

## Test

```bash
python3 -B -m unittest
omarchy plugin validate "$PWD"
```

## License

[MIT](LICENSE), the same as Omarchy.
