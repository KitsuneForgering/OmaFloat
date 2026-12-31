"""Bind staged third-party QML to Omarchy's live shell properties."""
import hashlib
import re


def island(text):
    # Change upstream defaults only. Explicit settings still win via cfg().
    for key in ("peekOnTrackChange", "peekOnAgentDone", "autoExpandPermission",
                "ambient", "ambientAudio"):
        text = text.replace(f"{key}: true,", f"{key}: false,")
    text = text.replace('if (Theme.reduceMotion) { island.intro = "done"; return }',
                        'if (!island.cfg("animateIntro") || Theme.reduceMotion) { island.intro = "done"; return }')
    # Keep the alarm and notification. Opening a page also requests keyboard focus.
    text = text.replace('      island.openPage("timer", "alert")\n      island.shake()\n', '')
    # A manual light/dark selection still belongs to the user. Without one,
    # infer contrast from the actual popup surface, including theme overlays.
    text = text.replace('readonly property bool lightMode: cfg("appearance") === "light"', '''
  readonly property bool followShell: userConfig.appearance === undefined
  readonly property bool lightMode: followShell
    ? Commons.Color.popups.background.hslLightness > Commons.Color.popups.text.hslLightness
    : cfg("appearance") === "light"
  Binding { target: Theme; property: "followShell"; value: island.followShell }'''.strip())
    text = text.replace('value: island.lightMode ? island.cfg("lightColor") : island.cfg("color")',
                        '''value: island.lightMode
    ? (island.userConfig.lightColor ?? (island.followShell ? Commons.Color.popups.background : island.cfg("lightColor")))
    : (island.userConfig.color ?? (island.followShell ? Commons.Color.popups.background : island.cfg("color")))''')
    text = text.replace('value: island.cfg("reduceMotion")', 'value: Commons.Style.reduceMotion || island.cfg("reduceMotion")')
    start = text.index("  // Text follows the Omarchy")
    end = text.index("  // Omarchy's default agent", start)
    return text[:start] + text[end:]


def palette(text):
    start = text.index("// Visual language")
    text = text[:start] + text[text.index("QtObject {", start):]
    text = text.replace('  id: theme', '  id: theme\n  property bool followShell: true')
    text = text.replace('property string font: "JetBrainsMono Nerd Font"',
                        'readonly property string font: Commons.Style.font.family')
    text = text.replace('return reduceMotion ? Math.min(value, 90) : value',
                        'return Commons.Style.duration(reduceMotion ? Math.min(value, 90) : value)')
    roles = {
        "inkColor": "popups.text", "edge": "popups.border", "popup": "popups.background",
        "chip": "popups.background", "focusRing": "accent", "orange": "warning",
        "red": "urgent", "blue": "accent",
    }
    for name, role in roles.items():
        key = f"readonly property color {name}: "
        text = text.replace(key, key + f"followShell ? Commons.Color.{role} : ")
    return text


def grid(text):
    # Use the same selection for hover and arrow navigation. Keep edit badges
    # round and preserve the grid geometry calculated for each output.
    text = text.replace('Qt.rgba(0.02, 0.03, 0.06, 0.34)', 'Commons.Util.alpha(Commons.Color.menu.background, 0.90)')
    text = text.replace('border.color: Qt.rgba(1, 1, 1, 0.14)', 'border.color: Commons.Color.menu.border')
    text = text.replace('color: Qt.rgba(1, 1, 1, 0.14)', 'color: Commons.Color.menu.background')
    text = text.replace('Qt.rgba(1, 1, 1, 0.14)', 'Commons.Color.menu.selectedBackground')
    text = text.replace('Qt.rgba(1, 1, 1, 0.18)', 'Commons.Color.menu.border')
    text = text.replace('Qt.rgba(1, 1, 1, 0.95)', 'Commons.Color.accent')
    text = text.replace('Qt.rgba(1, 1, 1, 0.25)', 'Commons.Color.menu.selectedBackground')
    text = re.sub(r'Qt.rgba\(1, 1, 1, (0\.\d+)\)', r'Commons.Util.alpha(Commons.Color.menu.text, \1)', text)
    text = text.replace('"#1b1e2b"', 'Commons.Color.menu.background')
    text = text.replace('badgeHover.containsMouse ? "#e74c3c" : "#33363f"',
                        'badgeHover.containsMouse ? Commons.Color.urgent : Commons.Color.menu.text')
    text = text.replace('removeHover.containsMouse ? "#e74c3c" : "#c0392b"',
                        'removeHover.containsMouse ? Qt.lighter(Commons.Color.urgent, 1.1) : Commons.Color.urgent')
    text = re.sub(r'color: "#ffffff"(?=\s+font.pixelSize: Math.round\(badge)', 'color: Commons.Color.menu.background', text)
    start = text.index('color: removeHover.containsMouse')
    text = text[:start] + text[start:].replace('"#ffffff"', 'Commons.Color.menu.background')
    text = text.replace('color: "#ffffff"\n                      font.pixelSize: panel.labelSize',
                        'color: tile.isSelected && !root.editMode ? Commons.Color.menu.selectedText : Commons.Color.menu.text\n                      font.pixelSize: panel.labelSize')
    text = text.replace('"#ffffff"', 'Commons.Color.menu.text')
    text = re.sub(r'(?m)^( +)font.pixelSize:', r'\1font.family: Commons.Style.font.family\n\1font.pixelSize:', text)
    text = re.sub(r'(?m)^ +style: Text.Raised\n +styleColor: .*\n', '', text)
    text = re.sub(r'radius: (?:height / 2|Math.round\([^\n]+\))', 'radius: Commons.Style.cornerRadius', text)
    text = text.replace('running: root.editMode\n', 'running: root.editMode && !Commons.Style.reduceMotion\n')
    text = text.replace('rotation: root.editMode', 'rotation: root.editMode && !Commons.Style.reduceMotion')
    text = text.replace('Easing.OutBack', 'Easing.OutCubic').replace('; easing.overshoot: 0.6', '')
    text = text.replace('                const move = pages.highlightMoveDuration;\n', '')
    text = re.sub(r'((?:duration|\w+Duration): )(\d+)', r'\1Commons.Style.duration(\2)', text)
    return text.replace('pages.highlightMoveDuration = move;', 'pages.highlightMoveDuration = Qt.binding(() => Commons.Style.duration(220));')


def dock_item(text):
    # Keep hover magnification and click feedback without moving the target.
    for start, end in (("  // macOS-style launch bounce", "  // Glyph ink"),
                       ("    // The launch bounce", "    // During the lens")):
        text = text[:text.index(start)] + text[text.index(end):]
    start = text.index("      // Bounce only")
    end = text.index("    // Click-and-hold", start)
    text = text[:start] + """      cell.dock.activate(cell.modelData, cell.entry)
    }

""" + text[end:]
    text = text.replace('TapHandler {\n    enabled: !cell.isRule\n    onTapped:',
                        'TapHandler {\n    id: launchTap\n    enabled: !cell.isRule\n    onTapped:', 1)
    return text.replace('iconHover.hovered ? 0.10 : 0', 'launchTap.pressed ? 0.18 : iconHover.hovered ? 0.10 : 0')


def adapt(plugins, island_id, grid_id):
    sources = [
        (plugins / island_id / "Island.qml", island, "807c5f08e643b0672f3d188d50d4e1b0a7eed8d2bfc8e0097070f84da37ca363"),
        (plugins / island_id / "components/Theme.qml", palette, "5336b72d842c1116c81c5d58c32446d3849724b0cccaaf3bf34095b23643f377"),
        (plugins / grid_id / "Launchpad.qml", grid, "9503517a6c5ea7d564e498c130819bbdd90146407c80e4be9a27fc09975dc3a0"),
        (plugins / "odock/DockItem.qml", dock_item, "15cd09f0965bbc4369b744dea7868e4a319978c06b642294b070ae1ab6f16df0"),
    ]
    for path, _, digest in sources:
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Incompatible shell theme adapter for {path}")
    for path, transform, _ in sources:
        text = transform(path.read_text())
        if "import qs.Commons\n" not in text:
            text = text.replace("import QtQuick\n", "import QtQuick\nimport qs.Commons as Commons\n", 1)
        path.write_text(text)


def adapt_icons(plugins):
    """Share the active set without requesting extra shell capabilities."""
    for path in plugins.rglob("*.qml"):
        text = path.read_text()
        if "Quickshell.iconPath(" not in text:
            continue
        # In the installed tree, omarchy/plugins and omafloat are under
        # the same config root. Some plugins also load nested runtime copies.
        depth = len(path.relative_to(plugins).parents) + 1
        module = "../" * depth + "omafloat/icons"
        text, count = re.subn(r"^import QtQuick$", f'import QtQuick\nimport "{module}" as OmaFloat',
                              text, count=1, flags=re.MULTILINE)
        if not count:
            raise RuntimeError(f"Incompatible icon adapter for {path}")
        text = text.replace("Quickshell.iconPath(", "OmaFloat.AppIcons.iconPath(")
        if path.name == "Spaces.qml":
            # appInfo memoizes the URL, including misses during the initial scan.
            anchor = "  function invalidateIcons() {"
            if text.count(anchor) != 1:
                raise RuntimeError(f"Incompatible icon cache for {path}")
            text = text.replace(anchor, """  Connections {
    target: OmaFloat.AppIcons
    function onIconsChanged() { root.invalidateIcons() }
    function onRevisionChanged() { root.invalidateIcons() }
    function onGeneratedChanged() { root.invalidateIcons() }
  }

""" + anchor)
            text = text.replace('if (agent) return { source: Qt.resolvedUrl("assets/"',
                                'if (agent) return { source: OmaFloat.AppIcons.drawing("omarchy-agent-" + agent.icon) || Qt.resolvedUrl("assets/"')
        path.write_text(text)
