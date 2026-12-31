pragma Singleton
import QtQuick
import Qt.labs.folderlistmodel
import Quickshell
import Quickshell.Io

// All plugin instances share this index. Omarchy replaces each drawing in
// place, so the URL must change even when the set of filenames is identical.
QtObject {
    id: root
    readonly property string current: Quickshell.env("HOME") + "/.local/state/omarchy/current"
    // Omarchy links the active set here, keeping existing user overrides.
    readonly property string dataHome: Quickshell.env("XDG_DATA_HOME") || Quickshell.env("HOME") + "/.local/share"
    readonly property string apps: dataHome + "/icons/hicolor/scalable/apps"
    property string revision: ""
    property var icons: ({})
    property var report: ({})
    readonly property var generated: report.revision === revision && report.icons ? report.icons : ({})
    readonly property string cache: (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache") + "/omafloat/iconforge"

    // Coalesce package transactions. No resident generator and no polling.
    readonly property Connections applications: Connections {
        target: DesktopEntries.applications
        function onValuesChanged() { root.schedule.restart() }
    }
    readonly property Timer schedule: Timer {
        interval: 1200
        running: true
        onTriggered: {
            if (root.sync.running) restart()
            else root.sync.running = true
        }
    }
    readonly property Process sync: Process {
        command: ["python3", Quickshell.env("HOME") + "/.config/omafloat/iconforge.py"]
        onExited: (code, status) => {
            if (code === 0) root.index.reload()
        }
    }
    readonly property FileView index: FileView {
        path: root.cache + "/index.json"
        watchChanges: true
        printErrors: false
        preload: true
        onFileChanged: reload()
        onLoadFailed: root.report = ({})
        onLoaded: {
            try { root.report = JSON.parse(text()) || ({}) }
            catch (error) { root.report = ({}) }
        }
    }

    function rebuild() {
        if (files.status !== FolderListModel.Ready) return
        const next = Object.create(null)
        for (let i = 0; i < files.count; ++i) {
            const name = files.get(i, "fileName")
            next[name.slice(0, -4)] = String(files.get(i, "fileUrl"))
        }
        icons = next
    }

    function drawing(name) {
        const key = String(name || "")
        // Never construct a file path from a desktop entry or notification.
        if (Object.prototype.hasOwnProperty.call(icons, key))
            return icons[key] + "?theme=" + encodeURIComponent(revision)
        const file = generated[key]
        if (typeof file === "string" && /^[a-f0-9]{64}-[a-f0-9]{64}\.svg$/.test(file))
            return "file://" + root.cache.split("/").map(encodeURIComponent).join("/") + "/" + file
        return ""
    }

    function iconPath(name, check) {
        return drawing(name) || Quickshell.iconPath(name, check)
    }

    readonly property FolderListModel files: FolderListModel {
        folder: "file://" + root.apps.split("/").map(encodeURIComponent).join("/")
        showDirs: false
        nameFilters: ["*.svg"]
        onStatusChanged: Qt.callLater(root.rebuild)
        onCountChanged: Qt.callLater(root.rebuild)
    }

    readonly property FileView changes: FileView {
        path: root.current + "/icons.revision"
        watchChanges: true
        preload: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            root.revision = text().trim()
            root.schedule.restart()
            Qt.callLater(root.rebuild)
        }
    }
}
