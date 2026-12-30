# Omarchy Backlight

[![Version](https://badgen.net/github/tag/jonaprieto/omarchy-backlight?label=version)](https://github.com/jonaprieto/omarchy-backlight/tags)
[![Omarchy plugin](https://badgen.net/badge/Omarchy/plugin/orange)](https://omarchy.org)
[![Built with QML](https://badgen.net/badge/built%20with/QML/green)](https://doc.qt.io/qt-6/qtqml-index.html)
[![Test](https://github.com/jonaprieto/omarchy-backlight/actions/workflows/test.yml/badge.svg)](https://github.com/jonaprieto/omarchy-backlight/actions/workflows/test.yml)
[![License: MIT](https://badgen.net/badge/license/MIT/blue)](LICENSE)

Set the keyboard light of an MSI laptop from the [Omarchy](https://omarchy.org) bar, and see which keys have a shortcut.

<img src="preview.png" alt="The keyboard light settings under the bar, with a map of the keyboard that colors each Super shortcut by type" width="800">

## Will it work on my laptop?

It works with one light controller, the MSI MysticLight MS-1563. Run this to check:

```bash
grep -ls 0003:00001462:00001563 /sys/class/hidraw/*/device/uevent
```

If it prints a path, your laptop has it. If it prints nothing, only the shortcut map works.

## Install

```bash
omarchy plugin add https://github.com/jonaprieto/omarchy-backlight.git --enable
```

Then let your account control the light. This copies a one-line device rule, [`70-mysticlight.rules`](70-mysticlight.rules), into the system:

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
