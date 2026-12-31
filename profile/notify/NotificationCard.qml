import QtQuick
import Quickshell
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// OmaFloat's card for jovibe.notify-center (MIT), drawn like Omarchy's own
// toast: the theme's notification surface, border widths, corners and type.
// The service still owns queueing, history, muting and actions.
Item {
  id: root

  property string app: ""
  property string appIcon: ""
  property string summary: ""
  property string body: ""
  property string image: ""
  property string actionsJson: "[]"
  property int urgency: 1
  property double timestamp: 0
  property bool dismissing: false
  property bool animationEnabled: true
  property bool stackedView: false
  property bool stackFront: false
  property bool selected: false
  property bool unread: false
  property string fontFamily: Style.fontFamily

  signal closeRequested()
  signal cardClicked()
  signal dismissRequested()
  signal muteRequested()
  signal settingsRequested()
  signal actionInvoked(string identifier)

  readonly property bool hovered: hover.hovered
  readonly property bool critical: urgency === 2
  // A card behind the front of a popup stack is only a shape: the surface is
  // translucent, so its text would read through the one in front.
  readonly property bool covered: stackedView && !stackFront
  readonly property color textColor: Commons.Color.notifications.text
  // Secondary text keeps enough of the text color to read on a weak panel.
  readonly property color dimColor: Util.alpha(textColor, 0.78)
  readonly property color accentColor: critical ? Commons.Color.urgent : Commons.Color.notifications.countdown

  readonly property string iconSource: {
    var value = String(image || "")
    if (value.length > 0) return value
    value = String(appIcon || "")
    if (value.length === 0) return ""
    if (value.indexOf("file://") === 0 || value.indexOf("image://") === 0) return value
    if (value.charAt(0) === "/") return Util.fileUrl(value)
    return Quickshell.iconPath(value, true)
  }

  readonly property var actionList: {
    try {
      var parsed = JSON.parse(String(actionsJson || "[]"))
      if (!Array.isArray(parsed)) return []
      return parsed.filter(function(a) { return a && a.identifier && a.identifier !== "default" })
    } catch (e) {
      return []
    }
  }

  property bool menuOpen: false
  property int clockTick: 0

  width: Style.space(380)
  implicitHeight: plate.contentTopInset + plate.contentBottomInset + content.implicitHeight + Style.space(20)
  height: implicitHeight
  clip: true
  opacity: dismissing ? 0 : 1

  Behavior on opacity {
    enabled: root.animationEnabled
    NumberAnimation { duration: Style.duration(160); easing.type: Easing.OutCubic }
  }

  Timer {
    interval: 30000
    repeat: true
    running: root.visible
    onTriggered: root.clockTick++
  }

  HoverHandler { id: hover }

  function timeAgo(ts) {
    var seconds = Math.max(0, Math.floor((Date.now() - Number(ts || 0)) / 1000))
    if (seconds < 60) return "now"
    if (seconds < 3600) return Math.floor(seconds / 60) + "m"
    if (seconds < 86400) return Math.floor(seconds / 3600) + "h"
    return Math.floor(seconds / 86400) + "d"
  }

  BorderSurface {
    id: plate
    anchors.fill: parent
    radius: Style.cornerRadius
    color: Commons.Color.notifications.background
    // A theme's own notification border must not hide that a card is critical.
    borderSpec: root.critical ? Border.flat(Commons.Color.urgent, Math.max(1, Style.space(2)))
      : Border.surfaceSpec("notifications", "border", Commons.Color.notifications.border,
                           Math.max(1, Style.space(2)))
  }

  // Hover and the keyboard's card use the theme's hover fill.
  Rectangle {
    anchors.fill: parent
    anchors.leftMargin: plate.borderLeft
    anchors.rightMargin: plate.borderRight
    anchors.topMargin: plate.borderTop
    anchors.bottomMargin: plate.borderBottom
    visible: !root.covered && (root.selected || root.hovered)
    color: Style.hoverFillFor(root.textColor, Commons.Color.accent)
  }

  MouseArea {
    anchors.fill: parent
    cursorShape: Qt.PointingHandCursor
    acceptedButtons: Qt.LeftButton | Qt.RightButton
    onClicked: function(mouse) {
      if (mouse.button === Qt.RightButton) root.menuOpen = !root.menuOpen
      else root.cardClicked()
    }
  }

  Row {
    id: content
    anchors.left: parent.left
    anchors.right: parent.right
    anchors.top: parent.top
    anchors.leftMargin: plate.contentLeftInset + Style.space(12)
    anchors.rightMargin: plate.contentRightInset + Style.space(12)
    anchors.topMargin: plate.contentTopInset + Style.space(10)
    spacing: Style.space(12)
    visible: !root.covered

    Rectangle {
      id: thumb
      width: Style.space(40)
      height: width
      radius: Style.cornerRadius
      color: picture.visible ? "transparent" : Style.normalFillFor(root.textColor, root.accentColor)

      Image {
        id: picture
        anchors.fill: parent
        source: root.iconSource
        sourceSize.width: thumb.width * Screen.devicePixelRatio
        sourceSize.height: thumb.height * Screen.devicePixelRatio
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        visible: root.iconSource.length > 0 && status === Image.Ready
      }

      Text {
        anchors.centerIn: parent
        visible: !picture.visible
        textFormat: Text.PlainText
        text: (root.app || "?").substring(0, 1).toUpperCase()
        color: root.textColor
        font.family: root.fontFamily
        font.pixelSize: Style.font.body
        font.bold: true
      }
    }

    Column {
      width: content.width - thumb.width - content.spacing
      spacing: Style.space(3)

      Item {
        width: parent.width
        height: Math.max(source.implicitHeight, close.height)

        Rectangle {
          id: dot
          visible: root.unread
          width: visible ? Style.space(6) : 0
          height: width
          radius: width / 2
          color: root.accentColor
          anchors.verticalCenter: parent.verticalCenter
        }

        Text {
          id: source
          anchors.left: dot.right
          anchors.leftMargin: root.unread ? Style.space(6) : 0
          anchors.right: stamp.left
          anchors.rightMargin: Style.space(6)
          anchors.verticalCenter: parent.verticalCenter
          textFormat: Text.PlainText
          text: root.app || "Notification"
          color: root.dimColor
          font.family: root.fontFamily
          font.pixelSize: Style.font.bodySmall
          elide: Text.ElideRight
        }

        Text {
          id: stamp
          anchors.right: close.left
          anchors.rightMargin: Style.space(4)
          anchors.verticalCenter: parent.verticalCenter
          textFormat: Text.PlainText
          text: { root.clockTick; return root.timeAgo(root.timestamp) }
          color: root.dimColor
          font.family: root.fontFamily
          font.pixelSize: Style.font.bodySmall
        }

        Button {
          id: close
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          iconText: "\u2715"
          tooltipText: "Dismiss"
          foreground: root.textColor
          iconSize: Style.font.bodySmall
          horizontalPadding: Style.space(5)
          verticalPadding: Style.space(2)
          onClicked: root.closeRequested()
        }
      }

      Text {
        width: parent.width
        visible: root.summary.length > 0
        textFormat: Text.PlainText
        text: root.summary
        color: root.textColor
        // The native toast sets its text in this family.
        font.family: "Liberation Sans"
        font.pixelSize: Style.font.title
        font.bold: true
        wrapMode: Text.Wrap
        elide: Text.ElideRight
        maximumLineCount: 2
      }

      Text {
        width: parent.width
        visible: root.body.length > 0
        textFormat: Text.PlainText
        text: root.body
        color: root.textColor
        font.family: "Liberation Sans"
        font.pixelSize: Style.font.subtitle
        wrapMode: Text.Wrap
        elide: Text.ElideRight
        maximumLineCount: root.selected || root.hovered ? 8 : 2
      }

      Flow {
        width: parent.width
        topPadding: Style.space(3)
        spacing: Style.space(6)
        visible: root.actionList.length > 0

        Repeater {
          model: root.actionList

          delegate: Button {
            required property var modelData
            text: String(modelData.text || modelData.identifier)
            bordered: true
            foreground: root.textColor
            fontSize: Style.font.bodySmall
            onClicked: root.actionInvoked(String(modelData.identifier))
          }
        }
      }

      // Right click: what to do about this sender.
      Flow {
        width: parent.width
        topPadding: Style.space(3)
        spacing: Style.space(6)
        visible: root.menuOpen

        Button {
          text: "Mute " + (root.app || "this app")
          bordered: true
          foreground: root.textColor
          fontSize: Style.font.bodySmall
          onClicked: { root.menuOpen = false; root.muteRequested() }
        }

        Button {
          text: "Settings"
          bordered: true
          foreground: root.textColor
          fontSize: Style.font.bodySmall
          onClicked: { root.menuOpen = false; root.settingsRequested() }
        }
      }
    }
  }
}
