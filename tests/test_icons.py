"""Load the shared icon resolver in a separate, windowless shell."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(shutil.which("qs"), "Quickshell is required")
class IconTest(unittest.TestCase):
    def test_set_replacement_and_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home / ".config"
            plugin = config / "omarchy/plugins/check"
            plugin.mkdir(parents=True)
            shutil.copytree(Path(__file__).resolve().parents[1] / "profile/icons", config / "omafloat/icons")
            current = home / ".local/state/omarchy/current"
            icons = current / "icons"
            icons.mkdir(parents=True)
            svg = icons / "test-icon.svg"
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8">'
                           '<rect width="8" height="8" fill="red"/></svg>')
            apps = home / ".local/share/icons/hicolor/scalable/apps"
            apps.mkdir(parents=True)
            (apps / svg.name).symlink_to(svg)
            (apps / "custom.svg").write_bytes(svg.read_bytes())
            (current / "icons.revision").write_text("one")
            (plugin / "Check.qml").write_text("""
import QtQuick
import Quickshell.Io
import "../../../omafloat/icons" as OmaFloat
Item {
    id: check
    property int phase: 0
    property string url: OmaFloat.AppIcons.iconPath("test-icon", true)
    Image { id: picture; source: check.url; asynchronous: true }
    FileView { id: revision; path: OmaFloat.AppIcons.current + "/icons.revision"; atomicWrites: true }
    Process { id: removeDrawing; command: ["unlink", OmaFloat.AppIcons.apps + "/test-icon.svg"] }
    Timer {
        running: true
        repeat: true
        interval: 40
        onTriggered: {
            if (check.phase === 0 && check.url.endsWith("/test-icon.svg?theme=one") && picture.status === Image.Ready) {
                check.phase = 1
                revision.setText("two")
            } else if (check.phase === 1 && check.url.endsWith("?theme=two") && picture.status === Image.Ready) {
                check.phase = 2
                removeDrawing.running = true
            } else if (check.phase === 2 && !OmaFloat.AppIcons.drawing("test-icon") &&
                       OmaFloat.AppIcons.drawing("custom").includes("/custom.svg?theme=two") &&
                       !OmaFloat.AppIcons.drawing("../test-icon") && !check.url.includes("test-icon.svg")) {
                console.log("PASS icon reload")
                Qt.quit()
            }
        }
    }
}
""")
            (home / "shell.qml").write_text(
                'import Quickshell\nimport QtQuick\nShellRoot { Loader { source: "file://" + '
                'Quickshell.env("HOME") + "/.config/omarchy/plugins/check/Check.qml" } }')
            env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=str(config), XDG_RUNTIME_DIR=tmp,
                       XDG_DATA_HOME=str(home / ".local/share"), XDG_CACHE_HOME=tmp, QT_QPA_PLATFORM="offscreen")
            result = subprocess.run(["qs", "-p", tmp], env=env, text=True, timeout=8,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertIn("PASS icon reload", result.stdout)
