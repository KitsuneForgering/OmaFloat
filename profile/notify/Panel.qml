import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// OmaFloat's notification center for jovibe.notify-center (MIT): the theme's
// own popup surface and controls around cards that look like Omarchy's toasts.
Panel {
  id: root
  moduleName: "jovibe.notify-center"
  ipcTarget: "notify-center"
  manageIpc: false

  property var anchorItem: null
  property var hostWidget: null
  property var service: null
  property bool settingsOpen: false
  property bool unreadOnly: false
  property int cursor: -1

  readonly property var barIdentity: hostWidget || root
  // The panel is a popup, not the bar: a bar's text color can be unreadable here.
  readonly property color contentForeground: Commons.Color.popups.text
  readonly property color dimForeground: Util.alpha(contentForeground, 0.78)
  readonly property string contentFontFamily: bar ? bar.fontFamily : Style.fontFamily
  readonly property var history: service ? service.history : []
  readonly property var entries: unreadOnly ? history.filter(function(e) { return !e.read }) : history
  readonly property var devices: service && service.devices ? service.devices : []
  readonly property int unread: service ? Number(service.unreadCount || 0) : 0
  readonly property bool dnd: service ? service.dnd === true : false

  onEntriesChanged: cursor = Math.min(cursor, entries.length - 1)

  function open() {
    settingsOpen = false
    cursor = -1
    if (service) service.refreshDevices()
    controller.show()
    Qt.callLater(function() { if (list) list.positionViewAtBeginning() })
  }

  function openSettings() {
    settingsOpen = true
    controller.show()
  }

  function close() {
    settingsOpen = false
    controller.hide()
  }

  function toggle() {
    if (opened) close()
    else open()
  }

  function switchPanel(direction) {
    if (bar && typeof bar.switchPanelFrom === "function")
      return bar.switchPanelFrom(barIdentity, direction)
    return false
  }

  function current() {
    return cursor >= 0 && cursor < entries.length ? entries[cursor] : null
  }

  function move(delta) {
    if (settingsOpen || entries.length === 0) return
    cursor = Math.max(0, Math.min(entries.length - 1, cursor + delta))
    list.positionViewAtIndex(cursor, ListView.Contain)
  }

  function invoke(key) {
    if (!service) return
    service.invokeHistory(String(key))
    close()
  }

  function invokeAction(key, identifier) {
    if (!service) return
    service.invokeHistoryAction(String(key), String(identifier))
    close()
  }

  function removeCurrent() {
    var entry = current()
    if (entry && service) service.removeHistory(String(entry.key))
  }

  function dayLabel(timestamp) {
    var day = new Date(Number(timestamp || 0))
    var now = new Date()
    var today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
    if (day >= today) return "Today"
    var yesterday = new Date(today)
    yesterday.setDate(today.getDate() - 1)
    return day >= yesterday ? "Yesterday" : "Earlier"
  }

  function deviceGlyph(kind) {
    var glyphs = { mouse: "\uF245", keyboard: "\uF11C", audio: "\uF025", drive: "\uF0A0",
                   printer: "\uF02F", phone: "\uF10B", monitor: "\uF108", device: "\uF287" }
    return glyphs[String(kind || "")] || "\uF128"
  }

  Item {
    id: rightEdgeAnchor
    parent: root.anchorItem && root.anchorItem.QsWindow && root.anchorItem.QsWindow.window
      ? root.anchorItem.QsWindow.window.contentItem : null
    width: 1
    height: 1
    x: parent ? parent.width - width : 0
    visible: false
  }

  KeyboardPanel {
    id: panel
    anchorItem: rightEdgeAnchor
    owner: root.barIdentity
    bar: root.bar
    open: root.opened
    centerOnBar: false
    focusTarget: keyCatcher
    contentWidth: panel.fittedContentWidth(Style.space(400), Style.space(440))
    contentHeight: panel.fittedContentHeight(Style.space(560), Style.space(620))

    PanelKeyCatcher {
      id: keyCatcher
      anchors.fill: parent
      onCloseRequested: root.settingsOpen ? root.settingsOpen = false : root.close()
      onMoveRequested: function(dx, dy) { if (dy !== 0) root.move(dy) }
      onActivateRequested: {
        var entry = root.current()
        if (entry) root.invoke(entry.key)
      }
      onTextKey: function(t) {
        if (!root.service) return
        var key = t.toLowerCase()
        if (key === "d") root.service.toggleDnd()
        else if (key === "s") root.settingsOpen = !root.settingsOpen
        else if (key === "m") root.service.markAllRead()
        else if (key === "u") root.unreadOnly = !root.unreadOnly
        else if (key === "x") root.removeCurrent()
      }

      // ---------------------------------------------------------------- header
      Item {
        id: header
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: headerButtons.implicitHeight

        Text {
          anchors.left: parent.left
          anchors.right: headerButtons.left
          anchors.verticalCenter: parent.verticalCenter
          textFormat: Text.PlainText
          text: root.settingsOpen ? "Notification settings" : "Notifications"
          color: root.contentForeground
          font.family: root.contentFontFamily
          font.pixelSize: Style.font.heading
          font.bold: true
          elide: Text.ElideRight
        }

        Row {
          id: headerButtons
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          spacing: Style.space(4)

          PanelAction {
            iconText: root.dnd ? "\uF1F6" : "\uF0F3"
            tooltipText: root.dnd ? "Do not disturb is on (D)" : "Do not disturb (D)"
            selected: root.dnd
            onClicked: if (root.service) root.service.toggleDnd()
          }

          PanelAction {
            iconText: root.settingsOpen ? "\u2039" : "\uF013"
            tooltipText: root.settingsOpen ? "Back (S)" : "Settings (S)"
            onClicked: root.settingsOpen = !root.settingsOpen
          }
        }
      }

      // ------------------------------------------------------------------ list
      Item {
        anchors.top: header.bottom
        anchors.topMargin: Style.space(10)
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        visible: !root.settingsOpen

        Item {
          id: toolbar
          anchors.top: parent.top
          anchors.left: parent.left
          anchors.right: parent.right
          height: filters.implicitHeight

          Row {
            id: filters
            spacing: Style.space(4)
            PanelAction {
              text: "All " + root.history.length
              selected: !root.unreadOnly
              onClicked: root.unreadOnly = false
            }
            PanelAction {
              text: "Unread " + root.unread
              selected: root.unreadOnly
              onClicked: root.unreadOnly = true
            }
          }

          Row {
            anchors.right: parent.right
            spacing: Style.space(4)
            PanelAction {
              text: "Mark read"
              visible: root.unread > 0
              onClicked: if (root.service) root.service.markAllRead()
            }
            PanelAction {
              text: "Clear"
              visible: root.history.length > 0
              onClicked: if (root.service) root.service.clearHistory()
            }
          }
        }

        ListView {
          id: list
          anchors.top: toolbar.bottom
          anchors.topMargin: Style.space(10)
          anchors.left: parent.left
          anchors.right: parent.right
          anchors.bottom: deviceRow.top
          anchors.bottomMargin: deviceRow.visible ? Style.space(8) : 0
          clip: true
          boundsBehavior: Flickable.StopAtBounds
          model: root.entries
          spacing: Style.space(8)

          delegate: Column {
            id: row
            required property int index
            required property var modelData
            readonly property string day: root.dayLabel(modelData.timestamp)
            width: list.width
            spacing: Style.space(6)

            PanelSectionHeader {
              visible: row.index === 0 || root.dayLabel(root.entries[row.index - 1].timestamp) !== row.day
              text: row.day
              foreground: root.contentForeground
              fontFamily: root.contentFontFamily
            }

            NotificationCard {
              width: row.width
              app: String(row.modelData.app || "")
              appIcon: String(row.modelData.appIcon || "")
              summary: String(row.modelData.summary || "")
              body: String(row.modelData.body || "")
              image: String(row.modelData.image || "")
              actionsJson: String(row.modelData.actionsJson || "[]")
              urgency: Number(row.modelData.urgency || 0)
              timestamp: Number(row.modelData.timestamp || 0)
              unread: !row.modelData.read
              selected: root.cursor === row.index
              animationEnabled: root.service ? root.service.animation : true
              fontFamily: root.contentFontFamily

              onCloseRequested: if (root.service) root.service.removeHistory(String(row.modelData.key))
              onMuteRequested: if (root.service) root.service.muteApp(String(row.modelData.app))
              onSettingsRequested: root.settingsOpen = true
              onActionInvoked: function(identifier) { root.invokeAction(row.modelData.key, identifier) }
              onCardClicked: root.invoke(row.modelData.key)
            }
          }
        }

        Text {
          anchors.centerIn: list
          visible: list.count === 0
          textFormat: Text.PlainText
          text: root.unreadOnly ? "Nothing unread" : "No notifications"
          color: root.dimForeground
          font.family: root.contentFontFamily
          font.pixelSize: Style.font.body
        }

        Flow {
          id: deviceRow
          anchors.left: parent.left
          anchors.right: parent.right
          anchors.bottom: parent.bottom
          height: visible ? childrenRect.height : 0
          visible: root.devices.length > 0
          spacing: Style.space(4)

          Repeater {
            model: root.devices
            delegate: PanelAction {
              required property var modelData
              iconText: root.deviceGlyph(modelData.kind)
              tooltipText: [modelData.name, modelData.detail].filter(Boolean).join(" \u00b7 ")
              onClicked: {
                if (!root.service || !modelData.action) return
                root.service.openDevice(modelData)
                root.close()
              }
            }
          }
        }
      }

      // -------------------------------------------------------------- settings
      Flickable {
        anchors.top: header.bottom
        anchors.topMargin: Style.space(14)
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        visible: root.settingsOpen
        contentWidth: width
        contentHeight: settings.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds

        Column {
          id: settings
          width: parent.width
          spacing: Style.space(10)

          SettingRow {
            label: "Popup position"
            Repeater {
              model: ["left", "center", "right"]
              delegate: PanelAction {
                required property string modelData
                text: modelData.charAt(0).toUpperCase() + modelData.slice(1)
                selected: root.service && root.service.position === modelData
                onClicked: if (root.service) root.service.setPosition(modelData, true)
              }
            }
          }

          SettingRow {
            label: "Popup seconds"
            Stepper {
              value: root.service ? root.service.timeout : 0
              onStepped: function(delta) { if (root.service) root.service.setTimeout(value + delta) }
            }
          }

          SettingRow {
            label: "Critical seconds"
            Stepper {
              value: root.service ? root.service.criticalTimeout : 0
              onStepped: function(delta) { if (root.service) root.service.setCriticalTimeout(value + delta) }
            }
          }

          SettingRow {
            label: "Popups on screen"
            Repeater {
              model: [1, 2, 3]
              delegate: PanelAction {
                required property int modelData
                text: String(modelData)
                selected: root.service && root.service.maxVisible === modelData
                onClicked: if (root.service) root.service.setMaxVisible(modelData)
              }
            }
          }

          SettingRow {
            label: "Animation"
            PanelAction {
              text: root.service && root.service.animation ? "On" : "Off"
              selected: root.service && root.service.animation === true
              onClicked: if (root.service) root.service.setAnimation(!root.service.animation)
            }
          }

          SettingRow {
            label: "Keep critical popups"
            PanelAction {
              text: root.service && root.service.stickyCritical ? "On" : "Off"
              selected: root.service && root.service.stickyCritical === true
              onClicked: if (root.service) root.service.setStickyCritical(!root.service.stickyCritical)
            }
          }

          PanelSectionHeader {
            text: "Muted apps"
            foreground: root.contentForeground
            fontFamily: root.contentFontFamily
          }

          Text {
            visible: !root.service || !root.service.mutedList || root.service.mutedList.length === 0
            textFormat: Text.PlainText
            text: "No apps muted"
            color: root.dimForeground
            font.family: root.contentFontFamily
            font.pixelSize: Style.font.bodySmall
          }

          Repeater {
            model: root.service ? root.service.mutedList : []
            delegate: SettingRow {
              required property string modelData
              label: modelData
              PanelAction {
                text: "Unmute"
                onClicked: if (root.service) root.service.unmuteApp(modelData)
              }
            }
          }
        }
      }
    }
  }

  component PanelAction: Button {
    foreground: root.contentForeground
    fontFamily: root.contentFontFamily
    fontSize: Style.font.bodySmall
    horizontalPadding: Style.space(8)
    verticalPadding: Style.space(4)
  }

  component SettingRow: Item {
    id: settingRow
    property string label: ""
    default property alias controls: controlRow.data

    width: parent ? parent.width : 0
    height: Math.max(labelText.implicitHeight, controlRow.implicitHeight)

    Text {
      id: labelText
      anchors.left: parent.left
      anchors.right: controlRow.left
      anchors.rightMargin: Style.space(8)
      anchors.verticalCenter: parent.verticalCenter
      textFormat: Text.PlainText
      text: settingRow.label
      color: root.contentForeground
      font.family: root.contentFontFamily
      font.pixelSize: Style.font.body
      elide: Text.ElideRight
    }

    Row {
      id: controlRow
      anchors.right: parent.right
      anchors.verticalCenter: parent.verticalCenter
      spacing: Style.space(4)
    }
  }

  component Stepper: Row {
    id: stepper
    property int value: 0
    signal stepped(int delta)
    spacing: Style.space(4)

    PanelAction { text: "\u2212"; onClicked: stepper.stepped(-1) }
    Text {
      width: Style.space(30)
      anchors.verticalCenter: parent.verticalCenter
      horizontalAlignment: Text.AlignHCenter
      textFormat: Text.PlainText
      text: stepper.value + "s"
      color: root.contentForeground
      font.family: root.contentFontFamily
      font.pixelSize: Style.font.bodySmall
    }
    PanelAction { text: "+"; onClicked: stepper.stepped(1) }
  }
}
