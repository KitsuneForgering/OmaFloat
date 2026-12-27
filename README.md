<p align="center">
  <img src="docs/media/omafloat.svg" alt="" width="72" height="72">
</p>

# OmaFloat

A floating-window profile for [Omarchy](https://omarchy.org). Windows open floating with title bars, sit next to a dock and a global menu, and can be snapped from the keyboard. Super+L switches the whole desktop back to tiling.

It is an optional layer on top of Omarchy. Your themes, native apps and most shortcuts stay, and one command takes you back.

**This first version is experimental.** It has been tried on one machine with one 1600×900 monitor. Read [known issues](#known-issues) before installing.

![Three floating windows with title bars on an Omarchy desktop, with a global menu at the top and a dock at the bottom](docs/media/desktop.png)

## What you get

- Floating windows by default, with close, maximize and minimize controls in the title bar
- A dock, a global menu and a workspace indicator that shows the apps on each workspace
- Keyboard snapping to the left half, right half or the whole usable area
- A window overview, an application grid and a Spotlight-style search
- One shortcut to switch between floating and tiling, remembered across reboots
- A reversible install: `--disable` and `--uninstall` restore your previous setup

## See it work

![Focus moving between three floating windows, then two of them snapping side by side and one filling the screen](docs/media/demo.gif)

[Watch the same demo as MP4](docs/media/demo.mp4) (11 seconds, no audio). It was recorded on a live session. The snap shortcuts were sent by a virtual keyboard; window placement and focus changes were scripted.

![The application grid filtered by the word "oma"](docs/media/launchpad.png)

## Requirements

- Omarchy `4.6.3-1` with Hyprland `0.57.2` and `omarchy-hyprland-titlebars`. The installer checks the revision, headers and ABI before activating anything. Other versions need the manifest to be reviewed again.
- Python 3, Git, Make, CMake, a C++23 compiler, pkg-config, Go 1.25 or newer, Hyprland headers, and the build dependencies of the modules (Lua, GTK4, libadwaita, gtk4-layer-shell, wayland-scanner)
- A healthy graphical session with Omarchy's `hyprbars` module. If other native modules are loaded, the installer stops before changing anything, because Hyprland does not report enough to reload them safely.
- Managed files must be regular files, and the configuration and backup folders must be on the same filesystem

The installer asks for missing packages from [packages.lock](profile/packages.lock) through `pkexec`, never `sudo`. Official packages go through `omarchy pkg add`. `pipeasio` comes from the AUR through `yay --sudo pkexec`, without a pinned revision. Installed packages are listed in `packages-installed.txt` in the state folder and are **not removed** on uninstall.

## Install

Native plugins run inside the compositor, so a crash can end your session. Save your work and review the sources in [plugins.lock](plugins.lock) first. Run this in your graphical session as your normal user:

```bash
git clone https://github.com/KitsuneForgering/OmaFloat.git
cd OmaFloat
./omafloat --dry-run    # preview, changes nothing
./omafloat --install
```

When it finishes, the desktop is in floating mode and the terminal asks whether to reboot. Press Enter to do it later with `omarchy system reboot`.

Keep this folder while the profile is installed.

OmaFloat shows the top bar on installation and reactivation. If it was hidden, disabling or uninstalling the profile hides it again. If the bar disappears while OmaFloat is already running, use `omarchy toggle bar off` to turn off Omarchy's hide-bar setting.

Running `./omafloat` with no options opens an interactive menu. It asks before applying changes: `y` or `yes` confirms, Enter cancels, `0` goes back or exits.

**If the installation fails, run the same command again.** Each component is cached in `${XDG_STATE_HOME:-$HOME/.local/state}/omafloat/build-cache/` as soon as it builds, and the cache survives rollback and uninstall. The installer prints `Reusing` for each one it recovers, after checking its source, revision, build method, architecture, contents, permissions and, for Hyprland modules, ABI. Anything missing or damaged is built again. Shell plugins are downloaded and validated on every install.

## Go back

```bash
./omafloat --disable      # previous Omarchy setup, keeps the build
./omafloat --enable       # turn it on again, no rebuild
./omafloat --uninstall    # previous Omarchy setup, ends the profile
```

These also work from a TTY if the graphical session is broken. After an abrupt interruption, use `--uninstall`.

`--enable` needs the same `plugins.lock` and `integrations.lock` as the install; if they changed, use `--install`. It restores panel settings saved in their own files, such as Spotlight's. Options stored inside `shell.json`, such as the dock's, return to the profile defaults.

## Shortcuts

| Shortcut | Action |
| --- | --- |
| Super+L | Switch the desktop between floating and tiling |
| Super+E | All windows (overview). See [known issues](#known-issues) |
| Super+Shift+E | Spotlight |
| Super+Alt+Space | Application grid |
| Super+D | Show the desktop, or bring the windows back |
| Super+Ctrl+Alt+Left / Right | Snap the floating window to a half |
| Super+Ctrl+Alt+Up | Fill the screen |
| Super+T | Float or tile one window (Omarchy) |

Super+L applies to all numbered workspaces, including future ones and new monitors. The choice survives reloads and logins. Special and named workspaces keep Omarchy's behavior. If you change the default in Appearance > Workspace Layout, the next Super+L starts from that, and `scrolling` goes back to floating.

While the profile is active it replaces Omarchy's three-layout cycle: Super+Alt+L, the XF86Display key and clicking the active workspace no longer cycle layouts. Per-workspace layout exceptions are kept in the backup and restored on uninstall.

## Known issues

- Super+E and Super+Shift+E have not been pressed in a live session yet.
- In the overview, title bars stay where they were while the windows shrink.
- Fill the screen places the bottom of the window under the dock.
- Super+D is not confirmed. The command behind it hides and restores windows, but the shortcut did not trigger it when sent by the test's virtual keyboard.
- Not yet tried in a live session: touchpad gestures, multiple or scaled monitors, lid handling, the optional integrations, and a full disable, enable and uninstall cycle.
- Occasional flicker has no confirmed cause. Compare `--effects standard` with `--effects reduced`.
- [hypr-kinetic-scroll](plugins.lock) does not publish a license file.

The automated tests simulate Hyprland and the desktop services. [todo.md](todo.md) (in Portuguese) tracks what is still open.

## Commands

| Command | Effect |
| --- | --- |
| `omafloat`, `omafloat --menu` | Open the interactive menu (without a terminal, `omafloat` prints help) |
| `omafloat --install` | Install and activate the base profile |
| `omafloat --install-all` | Install with all ten optional integrations |
| `omafloat --disable` | Restore Omarchy, keep the build |
| `omafloat --enable` | Turn a disabled profile back on |
| `omafloat --uninstall` | Restore Omarchy and end the profile |
| `omafloat --effects standard\|reduced\|full` | Choose the visual effects |
| `--dry-run` | Show the plan without changing anything; works with `--install-all` and `--with` |

To drop the `./` prefix in the current terminal, run `export PATH="$PWD:$PATH"` in the project folder.

### Effects

| Level | Behavior |
| --- | --- |
| `standard` (default) | Omarchy's effects, without HyprGlass or Dynamic Island glass |
| `reduced` | Also turns off Hyprland animations and blur |
| `full` | Loads HyprGlass and turns on Dynamic Island glass |

The choice persists across sessions.

## Optional integrations

Choose them at install time:

```bash
./omafloat --dry-run --with ripdrag,dethumb,xembsni
./omafloat --install --with ripdrag,dethumb,xembsni
./omafloat --tool ripdrag
```

Tools already on your system are reused. The rest are built from the revisions in [integrations.lock](profile/integrations.lock) into a private folder. Yabridge and PipeASIO come from system packages. To change the selection, uninstall and reinstall.

| `--with` name | Use and limits |
| --- | --- |
| [wnfp](https://github.com/Camstraps/wine-native-file-picker) | `--tool wnfp wine program.exe` uses the portal file picker for that process only. Its project advises against use with anti-cheat or competitive games. |
| [xembsni](https://github.com/jmylchreest/xembsni) | Converts XEmbed tray icons to StatusNotifierItem. Starts with the session. |
| [xwaylandvideobridge](https://github.com/KDE/xwaylandvideobridge) | `--tool xwaylandvideobridge` starts the bridge on demand. Native or Flatpak. You choose the window to share. |
| [heroic](https://github.com/flatrick/heroic_wine_xdg-open) | `--tool heroic ID --dry-run 'myapp://test'` shows the command for a Heroic app. |
| [yabridge](https://github.com/robbert-vdh/yabridge) | `--tool yabridge` shows status; `add` and `sync` are passed to yabridgectl. |
| [ripdrag](https://github.com/nik012003/ripdrag) | A File Shelf that accepts files and lets you drag them out. `--tool ripdrag file.pdf` offers a file for dragging. |
| [wl-clip-persist](https://github.com/Linus789/wl-clip-persist) | Keeps copied content after the app closes, up to 16 MiB, filtering KDE's password hint. Other sensitive data may still persist. |
| [gtk-nocsd](https://codeberg.org/MorsMortium/GTK-NoCSD) | `--tool gtk-nocsd app` applies the library to that program and its children only. It may interfere with controls built into a header bar. |
| [pipeasio](https://github.com/M0n7y5/pipeasio) | `--tool pipeasio` opens settings or lists targets; `--tool pipeasio register "$HOME/.wine-audio"` registers in an initialized prefix. |
| [dethumb](https://github.com/sachesi/dethumb) | Thumbnails for .desktop and .exe files. Direct use: `--tool dethumb app.exe icon.png 128`. |

To register a Heroic protocol:

```bash
./omafloat --install --with ripdrag --heroic-protocol myapp=123
```

Replace `123` with the file name in `~/.config/heroic/GamesConfig/`, without `.json`. The option includes `heroic` automatically and can be repeated. An existing handler preference is kept.

Build needs: Cargo for the Rust tools; GTK4 for ripdrag; Make and libadwaita headers for GTK-NoCSD; MinGW (32 and 64 bit) and winebuild for WNFP, plus bubblewrap and a file portal to use it; Qt6, KF6, ECM, KPipeWire and XCB for the XWayland bridge; jq and desktop-file-utils for Heroic.

xembsni and wl-clip-persist run as temporary user services tied to the session, and a running instance is not duplicated. Rollback stops those units and removes the registrations it created, keeping edited ones. Explicit `--tool` actions, such as registering a Wine driver, have their own lifecycle.

## Bar, dock and apps

The Dynamic Island sits in the center, the global menu on the left, and [Spaces](https://github.com/tornikegomareli/omarchy-spaces) on the right before the tray. Hover a workspace to preview its windows, scroll to switch, right-click for settings. The tray holds the calendar, player and secondary controls.

Press Super+Space and select **Apps** to open [Launchpad](https://github.com/AndyWeiBoan/omarchy-launchpad). Type to filter, Tab to change page, Enter to open. You can still search for apps directly in the Omarchy menu. Disabling or removing OmaFloat restores the previous Apps action.

The dock inherits the position and pinned apps of Omarchy's dock. It hides while the workspace has windows and comes back when the pointer touches its edge. It stays out on an empty workspace, unless Omarchy's dock is set to `hidden`; `always` does not keep it on screen. With the dock `off`, Omarchy's minimize command is unavailable too.

Widgets are sized for the shortest active screen, using compact cards and up to three columns. Alt+Tab switches apps and Alt+\` switches windows of the same app.

HyprDynamicMonitors is configured in `~/.config/omafloat/hyprdynamicmonitors` but not started, so there is no second monitor manager. Clamshell is available in the panel; turning it on can keep a laptop running with the lid closed.

### Gestures

Registered only when Omarchy's default gestures are enabled, and not yet tested on hardware.

| Gesture | Action |
| --- | --- |
| Two fingers | Kinetic scrolling |
| Three fingers up / down | Overview / show desktop |
| Four fingers sideways | Previous / next workspace |

## What the installer changes

1. Prepares the pinned revisions in a temporary area, validates the shell manifests, adapts ODock, Oma Top Menu and AltTab, and builds or reuses HyMission, kinetic scrolling, Confined Floats, HyprGlass and HyprDynamicMonitors.
2. Saves an inventory and the managed files. Disables your previous third-party plugins and the native dock, notification, audio and workspace components that are being replaced. Lock and authentication are untouched.
3. Moves your whole previous plugin folder to the backup, including inactive plugins and uncommitted changes, then activates the new set.
4. Checks shell registration and configuration errors. Each plugin swap waits up to 30 seconds, with one shell restart if Spaces is missing from the bar. On failure or timeout, the previous setup is restored. Each login checks the ABI again and leaves incompatible modules off.

## Recovery

State lives in `${XDG_STATE_HOME:-$HOME/.local/state}/omafloat`. `active.json` names the current `backup-*` folder, which holds the inventory, the manifest used and your previous files in `before/`.

`~/.config/hypr/monitors.lua` is never overwritten on rollback; if it changed since install, you are told where the original is. Removed profile settings are kept in `after/` so you can recover later edits. They may contain personal data and take up space. Rollback covers the paths listed by `--dry-run`. It does not revert system packages, accounts, app data, caches or changes a plugin made elsewhere. Without IPC, files are restored and you need to restart the session.

To update to a new revision, uninstall first, update this folder, then install again.

## Development

```bash
python3 -B -m unittest discover -s tests -v
```

Design notes are in [docs/](docs/), in Portuguese.

## License

[MIT](LICENSE). Third-party plugins and tools are downloaded from their own repositories and keep their own licenses.
