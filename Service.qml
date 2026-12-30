import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.Commons as Commons

Item {
  id: root

  readonly property alias settings: saved
  property var status: ({ error: "", modes: [], shortcuts: {} })
  property int held: 0

  readonly property var kindColours: ({
    number: "#ffb000", window: "#2f7dff", app: "#22d35a", edit: "#00c8d8", media: "#ff2fa8", system: "#ff4030"
  })
  readonly property var effects: ({
    steady: { mode: "steady", speed: 0 },
    slowFade: { mode: "cycle", speed: 0, fades: true },
    fade: { mode: "cycle", speed: 1, fades: true },
    breathing: { mode: "breathing", speed: 1 },
    rainbow: { mode: "cycle", speed: 0, palette: ["ff0000", "ff6000", "ffd000", "00ff00", "00c0ff", "2000ff", "c000ff"] },
    aurora: { mode: "cycle", speed: 0, palette: ["00ff60", "00ffa0", "00c0ff", "4060ff", "8030ff", "4060ff", "00c0ff"] },
    ocean: { mode: "cycle", speed: 0, palette: ["0020ff", "0060ff", "00a0ff", "00e0ff", "00a0ff", "0060ff"] },
    ember: { mode: "cycle", speed: 0, palette: ["ff1000", "ff3000", "ff5000", "ff7800", "ff5000", "ff3000"] }
  })
  readonly property var fadeLevels: [1, 0.7, 0.35, 0.12, 0.35, 0.7]
  readonly property int superOrAlt: 72

  readonly property var offered: Object.keys(effects).filter(name => status.modes.length === 0 || status.modes.includes(effects[name].mode))
  readonly property string effect: offered.includes(saved.effect) ? saved.effect : "steady"
  readonly property bool usesColour: !effects[effect].palette
  readonly property string colour: saved.colour || hex(Commons.Color.accent)
  readonly property string heldKind: held & superOrAlt && saved.showHeld ? status.shortcuts[held]?.main ?? "" : ""
  readonly property string light: {
    if (!saved.on) return command("off", 0, 0, ["000000"])
    if (heldKind) return command(effects.steady.mode, 0, saved.level, [kindColours[heldKind].slice(1)])
    const chosen = effects[effect]
    return command(chosen.mode, chosen.speed, saved.level, chosen.palette ?? (chosen.fades ? fadeLevels.map(dimmed) : [colour]))
  }

  function command(mode, speed, level, colours) { return ["light", mode, speed, level, ...colours].join(" ") }
  function dimmed(factor) {
    return colour.match(/../g).map(part => Math.round(parseInt(part, 16) * factor).toString(16).padStart(2, "0")).join("")
  }
  function hex(value) { return value.toString().slice(-6) }
  function send(command) {
    if (worker.running) worker.write(command + "\n")
  }
  function setLevel(level) {
    saved.on = level > 0
    if (level > 0) saved.level = Math.min(10, level)
  }
  function step(change) {
    setLevel(Math.max(0, (saved.on ? saved.level : 0) + change))
    showLevel()
  }
  function toggle() {
    saved.on = !saved.on
    showLevel()
  }
  function showLevel() {
    Quickshell.execDetached(["omarchy-osd", "-i", "keyboard", "-p", String(saved.on ? saved.level * 10 : 0)])
  }

  onLightChanged: send(light)

  FileView {
    path: Commons.Color.stateHome + "/omarchy/backlight.json"
    blockLoading: true
    printErrors: false
    onAdapterUpdated: writeAdapter()
    JsonAdapter {
      id: saved
      property bool on: true
      property int level: 10
      property string effect: "steady"
      property string colour: ""
      property bool showHeld: true
    }
  }

  Connections {
    target: Hyprland
    function onRawEvent(event) {
      if (event.name === "configreloaded") {
        root.held = 0
        root.send("binds")
      } else if (event.name === "custom" && event.data.startsWith("backlight:")) {
        root.held = parseInt(event.data.slice(10)) || 0
      }
    }
  }

  IpcHandler {
    target: "jonaprieto.backlight"
    function up(): void { root.step(1) }
    function down(): void { root.step(-1) }
    function toggle(): void { root.toggle() }
  }

  Process {
    id: worker
    running: true
    stdinEnabled: true
    command: ["python3", "-B", Qt.resolvedUrl("backlight.py").toString().replace(/^file:\/\//, "")]
    onStarted: {
      root.send("binds")
      root.send(root.light)
    }
    stdout: SplitParser { onRead: line => root.status = JSON.parse(line) }
  }
}
