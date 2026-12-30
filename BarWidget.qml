pragma ComponentBehavior: Bound
import QtQuick
import qs.Commons
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "jonaprieto.backlight"
  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  readonly property var service: bar?.shell?.serviceFor(moduleName) ?? null
  readonly property var saved: service?.settings ?? null
  readonly property bool on: saved?.on ?? false
  readonly property int held: service?.held ?? 0
  readonly property int mask: held || pinned
  readonly property var shown: service?.status.shortcuts[mask]?.keys ?? ({})
  property int pinned: 64
  property bool opened: false
  property string hovered: ""

  readonly property var modifiers: [
    { bit: 64, name: "Super" }, { bit: 1, name: "Shift" }, { bit: 4, name: "Ctrl" }, { bit: 8, name: "Alt" }
  ]
  readonly property var swatches: ["ffffff", "ff2000", "ff7000", "ffd000", "00ff40", "00c8ff", "2040ff", "b000ff", "ff2090"]
  readonly property var rows: [
    [["ESCAPE", 1, "Esc"], ["F1", 1], ["F2", 1], ["F3", 1], ["F4", 1], ["F5", 1], ["F6", 1], ["F7", 1], ["F8", 1], ["F9", 1], ["F10", 1], ["F11", 1], ["F12", 1], ["PRINT", 1, "PrtSc"], ["INSERT", 1, "Ins"], ["DELETE", 1, "Del"]],
    [["GRAVE", 1, "`"], ["1", 1], ["2", 1], ["3", 1], ["4", 1], ["5", 1], ["6", 1], ["7", 1], ["8", 1], ["9", 1], ["0", 1], ["MINUS", 1, "−"], ["EQUAL", 1, "="], ["BACKSPACE", 2, "⌫"], ["HOME", 1, "Home"]],
    [["TAB", 1.5, "Tab"], ["Q", 1], ["W", 1], ["E", 1], ["R", 1], ["T", 1], ["Y", 1], ["U", 1], ["I", 1], ["O", 1], ["P", 1], ["BRACKETLEFT", 1, "["], ["BRACKETRIGHT", 1, "]"], ["BACKSLASH", 1.5, "\\"], ["PAGE_UP", 1, "PgUp"]],
    [["", 1.75, "Caps"], ["A", 1], ["S", 1], ["D", 1], ["F", 1], ["G", 1], ["H", 1], ["J", 1], ["K", 1], ["L", 1], ["SEMICOLON", 1, ";"], ["APOSTROPHE", 1, "'"], ["RETURN", 2.25, "Enter"], ["PAGE_DOWN", 1, "PgDn"]],
    [["", 2.25, "Shift"], ["Z", 1], ["X", 1], ["C", 1], ["V", 1], ["B", 1], ["N", 1], ["M", 1], ["COMMA", 1, ","], ["PERIOD", 1, "."], ["SLASH", 1, "/"], ["", 1.75, "Shift"], ["UP", 1, "↑"], ["END", 1, "End"]],
    [["", 1.25, "Ctrl"], ["", 1.25, "Fn"], ["", 1.25, "Super"], ["", 1.25, "Alt"], ["SPACE", 5, "Space"], ["", 1, "Alt"], ["", 1, "Fn"], ["", 1, "Ctrl"], ["LEFT", 1, "←"], ["DOWN", 1, "↓"], ["RIGHT", 1, "→"]]
  ]

  function close() { opened = false }
  function kindColour(kind) { return service.kindColours[kind] }
  function chord(key) {
    return modifiers.filter(modifier => mask & modifier.bit).map(modifier => modifier.name).concat(key).join(" + ")
  }

  onOpenedChanged: {
    pinned = 64
    hovered = ""
  }
  onMaskChanged: hovered = ""

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: root.on ? "󰌌" : "󰌐"
    dimmed: !root.on
    tooltipText: root.opened ? "" : strings.t("title")
    onPressed: function(mouseButton) {
      if (mouseButton === Qt.RightButton) root.service?.toggle()
      else root.opened = !root.opened
    }
  }

  component Label: Text {
    textFormat: Text.PlainText
    color: Commons.Color.popups.text
    font.family: Style.font.family
    font.pixelSize: Style.font.body
  }
  component Choice: Button {
    foreground: Commons.Color.popups.text
  }
  component Line: Row {
    id: line
    required property string name
    spacing: Style.space(6)
    Label {
      width: Style.space(110)
      anchors.verticalCenter: parent.verticalCenter
      text: strings.t(line.name)
    }
  }

  PopupCard {
    id: popup
    anchorItem: root
    bar: root.bar
    owner: root
    open: root.opened
    contentWidth: popup.fittedContentWidth(Style.space(860))
    contentHeight: popup.fittedContentHeight(column.implicitHeight)

    Column {
      id: column
      width: parent.width
      spacing: Style.space(10)

      Toggle {
        width: parent.width
        foreground: Commons.Color.popups.text
        label: strings.t("title")
        checked: root.on
        onClicked: root.service.toggle()
      }
      Label {
        visible: text !== ""
        width: parent.width
        wrapMode: Text.WordWrap
        color: Commons.Color.urgent
        text: root.service?.status.error ? strings.t("error." + root.service.status.error) : ""
      }

      Line {
        name: "brightness"
        PanelSlider {
          width: Style.space(300)
          anchors.verticalCenter: parent.verticalCenter
          bar: root.bar
          minimum: 1
          maximum: 10
          step: 1
          integer: true
          value: root.saved?.level ?? 10
          onReleased: value => root.service.setLevel(value)
        }
      }
      Line {
        name: "colour"
        enabled: root.service?.usesColour ?? false
        opacity: enabled ? 1 : 0.35
        Choice {
          text: strings.t("theme")
          selected: root.saved?.colour === ""
          onClicked: root.saved.colour = ""
        }
        Repeater {
          model: root.swatches
          Rectangle {
            id: swatch
            required property string modelData
            readonly property bool chosen: root.saved?.colour === modelData
            anchors.verticalCenter: parent?.verticalCenter
            width: Style.space(24)
            height: width
            radius: width / 2
            color: "#" + modelData
            border.width: chosen ? 3 : 1
            border.color: chosen ? Commons.Color.popups.text : Qt.alpha(Commons.Color.popups.text, 0.3)
            MouseArea {
              anchors.fill: parent
              cursorShape: Qt.PointingHandCursor
              onClicked: root.saved.colour = swatch.modelData
            }
          }
        }
      }
      Line {
        name: "effect"
        Repeater {
          model: Object.keys(root.service?.effects ?? {})
          Choice {
            required property string modelData
            text: strings.t("effect." + modelData)
            selected: root.service?.effect === modelData
            onClicked: root.saved.effect = modelData
          }
        }
      }

      PanelSeparator { width: parent.width }

      Line {
        name: "shortcuts"
        Repeater {
          model: root.modifiers
          Choice {
            required property var modelData
            text: modelData.name
            selected: (root.mask & modelData.bit) !== 0
            onClicked: root.pinned ^= modelData.bit
          }
        }
      }

      Item {
        id: board
        readonly property real unit: width / 16
        width: parent.width
        height: unit * root.rows.length * 0.85
        LayoutMirroring.enabled: false
        LayoutMirroring.childrenInherit: true
        Column {
          Repeater {
            model: root.rows
            Row {
              id: keyRow
              required property var modelData
              Repeater {
                model: keyRow.modelData
                Item {
                  id: key
                  required property var modelData
                  readonly property var shortcut: root.shown[modelData[0]] ?? null
                  readonly property string label: modelData[2] ?? modelData[0]
                  readonly property color tint: shortcut ? root.kindColour(shortcut[0]) : Commons.Color.popups.text
                  width: modelData[1] * board.unit
                  height: board.unit * 0.85
                  Rectangle {
                    anchors.fill: parent
                    anchors.margins: Style.space(1.5)
                    radius: Math.min(Style.cornerRadius, Style.space(6))
                    color: Qt.alpha(key.tint, key.shortcut ? 0.35 : 0.04)
                    border.width: 1
                    border.color: Qt.alpha(key.tint, key.shortcut ? 0.8 : 0.12)
                    Column {
                      anchors.centerIn: parent
                      width: parent.width - Style.space(4)
                      Label {
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        text: key.label
                        opacity: key.shortcut ? 1 : 0.4
                      }
                      Label {
                        visible: key.shortcut !== null
                        width: parent.width
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                        text: key.shortcut?.[1] ?? ""
                        opacity: 0.75
                        font.pixelSize: Style.font.caption * 0.8
                      }
                    }
                  }
                  HoverHandler {
                    enabled: key.shortcut !== null
                    onHoveredChanged: {
                      const line = root.chord(key.label) + ": " + key.shortcut?.[1]
                      if (hovered) root.hovered = line
                      else if (root.hovered === line) root.hovered = ""
                    }
                  }
                }
              }
            }
          }
        }
      }

      Item {
        width: parent.width
        height: legend.implicitHeight
        Row {
          id: legend
          visible: root.hovered === ""
          spacing: Style.space(14)
          Repeater {
            model: Object.keys(root.service?.kindColours ?? {})
            Row {
              id: entry
              required property string modelData
              spacing: Style.space(5)
              Rectangle {
                width: Style.space(9)
                height: width
                radius: Style.space(2)
                color: root.kindColour(entry.modelData)
                anchors.verticalCenter: parent.verticalCenter
              }
              Label { text: strings.t("kind." + entry.modelData) }
            }
          }
        }
        Label { visible: root.hovered !== ""; text: root.hovered }
      }

      Toggle {
        width: parent.width
        foreground: Commons.Color.popups.text
        label: strings.t("held")
        description: strings.t("held.hint")
        checked: root.saved?.showHeld ?? false
        onClicked: root.saved.showHeld = !root.saved.showHeld
      }
    }
  }
}
