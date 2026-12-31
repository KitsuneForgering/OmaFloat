<p align="center">
  <img src="docs/media/omafloat.svg" alt="" width="72" height="72">
</p>

# OmaFloat

OmaFloat opens windows with title bars on [Omarchy](https://omarchy.org). Drag them where you want, snap two side by side from the keyboard, or press **Super+L** to switch all numbered workspaces back to tiling.

[Demo](#see-it-work) · [Requirements](#requirements) · [Install](#install) · [Shortcuts](#shortcuts) · [Recovery](#recovery) · [Changelog](CHANGELOG.md)

**Experimental.** This profile targets Omarchy `4.6.3-1` and Hyprland `0.57.2`. Live testing has been limited to one machine at 1600×900. Check the [known issues](#known-issues) before installing.

![Three floating windows with title bars on an Omarchy desktop, with a global menu at the top and a dock at the bottom](docs/media/desktop.png)

## What you get

- Floating windows by default, with close, maximize and minimize controls in the title bar
- A dock, a global menu and a workspace indicator that shows the apps on each workspace
- Keyboard snapping to the left half, right half or the whole usable area
- A window overview, an application grid and a search panel
- One shortcut to switch between floating and tiling, remembered across reboots
- A reversible install: `--disable` and `--uninstall` restore your previous setup

## See it work

![Focus moving between three floating windows, then two of them snapping side by side and one filling the screen](docs/media/demo.gif)

[Watch the same demo as MP4](docs/media/demo.mp4) (11 seconds, no audio). It was recorded on a live session. The snap shortcuts were sent by a virtual keyboard; window placement and focus changes were scripted.

Choose **Apps** from the Super+Space menu to open the app grid, then type to filter the grid.

![The application grid filtered by the word "oma"](docs/media/launchpad.png)

## Requirements

- Omarchy `4.6.3-1` with Hyprland `0.57.2` and `omarchy-hyprland-titlebars`. The installer checks the revision, headers and ABI before activating anything. Other versions need the manifest to be reviewed again.
- Python 3, Git, Make, CMake, a C++23 compiler, pkg-config, Go 1.25 or newer, Hyprland headers, and the build dependencies of the modules (Lua, GTK4, libadwaita, gtk4-layer-shell, wayland-scanner)
- A healthy graphical session with Omarchy's `hyprbars` module. If other native modules are loaded, the installer stops before changing anything, because Hyprland does not report enough to reload them safely.
- Managed files must be regular files, and the configuration and backup folders must be on the same filesystem

The installer asks for missing packages from [packages.lock](profile/packages.lock) through `pkexec`, never `sudo`. Official packages go through `omarchy pkg add`. `pipeasio` comes from the AUR through `yay --sudo pkexec`, without a pinned revision. Installed packages are listed in `packages-installed.txt` in the state folder and are **not removed** on uninstall.

## Install

Native plugins run inside the compositor, so a crash can end your session. Save your work and review [plugins.lock](plugins.lock) first.

From a terminal in your Omarchy session, clone [v0.1.3](https://github.com/KitsuneForgering/OmaFloat/releases/tag/v0.1.3) and preview the changes as your normal user.

```bash
git clone --branch v0.1.3 https://github.com/KitsuneForgering/OmaFloat.git
cd OmaFloat
./omafloat --dry-run
```

Check which plugins will be replaced, which files will be backed up and which packages are missing. Run the next command when you're ready to apply the base profile.

```bash
./omafloat --install
```

When it finishes, the desktop is in floating mode and the terminal asks whether to reboot. Press Enter to do it later with `omarchy system reboot`.

Open two windows. Press **Super+Ctrl+Alt+Left** in one and **Super+Ctrl+Alt+Right** in the other to place them side by side. Keep the checkout so you can [disable or uninstall the profile](#go-back).

OmaFloat shows the top bar on installation and reactivation. If it was hidden, disabling or uninstalling the profile hides it again.

Running `./omafloat` with no options opens an interactive menu. It asks before applying changes: `y` or `yes` confirms, Enter cancels, `0` goes back or exits.

If installation stops, follow the [recovery instructions](#recovery) before retrying.

## Go back

```bash
./omafloat --disable      # previous Omarchy setup, keeps the build
./omafloat --enable       # turn it on again, no rebuild
./omafloat --uninstall    # previous Omarchy setup, ends the profile
```

Run `--enable` in a working Omarchy session. If the graphical session is broken, you can restore files from a TTY with `--disable` or `--uninstall`. After an interrupted installation, use `--uninstall`.

`--enable` needs the same `plugins.lock` and `integrations.lock` as the install. If either changed, use `--install`. Reactivation restores Spaces and OmaWidgets preferences from the last active profile along with panel settings saved in their own files, such as Spotlight's. The dock picks up the current Omarchy pins and position.

## Shortcuts

| Shortcut | Action |
| --- | --- |
| Super+L | Switch the desktop between floating and tiling |
| Super+E | All windows (overview). See [known issues](#known-issues) |
| Super+Shift+E | Search |
| Super+Space → Apps | Open the app grid from the Omarchy menu |
| Super+Alt+Space | Open the app grid directly |
| Super+D | Show the desktop, or bring the windows back |
| Super+Ctrl+Alt+Left / Right | Snap the floating window to a half |
| Super+Ctrl+Alt+Up | Fill the screen |
| Super+T | Float or tile one window (Omarchy) |
| Super+F | Toggle full screen across the entire monitor (Omarchy) |
| Super+Alt+F | Toggle maximization within the usable area (Omarchy) |

Super+L applies to all numbered workspaces, including future ones and new monitors. The choice survives reloads and logins. Special and named workspaces keep Omarchy's behavior. If you change the default in Appearance > Workspace Layout, the next Super+L starts from that, and `scrolling` goes back to floating.

While the profile is active it replaces Omarchy's three-layout cycle: Super+Alt+L, the XF86Display key and clicking the active workspace no longer cycle layouts. Per-workspace layout exceptions are kept in the backup and restored on uninstall.

## Workspaces and monitors

Numbering follows the active screens. One screen (laptop alone, clamshell or mirrored) starts at workspace 1. A second extended screen gets the next block of ten, 11-20.

## Known issues

- Workspace numbering has not been tried live with an external monitor. In the simulation, windows from the external monitor moved to the laptop after closing and reopening the lid.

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
| `omafloat --reinstall-all` | Restore Omarchy, then install every optional integration without a reboot prompt |
| `omafloat --disable` | Restore Omarchy, keep the build |
| `omafloat --enable` | Turn a disabled profile back on |
| `omafloat --uninstall` | Restore Omarchy and end the profile |
| `omafloat --effects standard\|reduced\|full` | Choose the visual effects |
| `--dry-run` | Show the plan without changing anything; works with `--install-all` and `--with` |

`--reinstall-all` keeps saved Heroic protocols unless you supply replacements. With no active profile it performs a full install. The shell and Hyprland reload during the switch. If the new build fails, the previous build remains available through `--enable` when the lockfiles still match. Preview with `./omafloat --reinstall-all --dry-run`.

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

Low-urgency notifications go straight to history unless they are transient, contain actions or a link, or update a visible popup. Normal and critical alerts keep their usual behavior. Do Not Disturb and app mute settings still apply.

By default, track changes and completed agent tasks update the island quietly. Permission requests show a brief banner. Timers keep their alarm and notification without opening a panel. The island still honors explicit settings in `~/.config/omarchy/dynamic-island.json`, including `peekOnTrackChange`, `peekOnAgentDone`, `autoExpandPermission`, `ambient`, `ambientAudio` and `animateIntro`.

App icons follow the set selected with `omarchy icons set` and the colors drawn by the current theme. The dock, app grid, Alt+Tab, Spaces and other panels share one index of the user's scalable application icons. A theme change refreshes the artwork in place. Explicit image paths and file previews remain intact.

### Iconforge

When Papercraft is selected, the shell checks for missing app icons on startup, after application changes and when Omarchy refreshes its icons. The installer builds the C converter. The shell runs it on demand, with no persistent service.

| Command | Result |
| --- | --- |
| `./omafloat --icons-audit` | Check visible desktop entries without changing files |
| `./omafloat --icons-sync` | Refresh missing icons and print coverage |
| `./omafloat --icons-report` | Read the last saved report |

User icons and official drawings take priority. Iconforge keeps simple SVG paths, traces PNGs and complex SVGs with up to five colors, and renders the templates through Omarchy's icon palette. Fine details may be simplified. An unsupported or missing source leaves the usual desktop fallback in place.

The cache lives under `$XDG_CACHE_HOME/omafloat/iconforge` (normally `~/.cache/omafloat/iconforge`). Only the adapted OmaFloat panels read it. Switching icon sets, disabling or uninstalling the profile leaves the cache on disk and stops using the generated artwork. After updating from a build without the icon adapter, reinstall the profile to update the staged plugins.

The app grid uses Omarchy's menu colors, selection and font. Dynamic Island follows the shell's popup palette by default. An explicit light or dark choice in the island takes precedence. Both plugins read the shell's motion preference. These adaptations run on staged plugin copies during installation.

The Dynamic Island sits in the center, the global menu on the left, and [Spaces](https://github.com/tornikegomareli/omarchy-spaces) on the right before the tray. Hover a workspace to preview its windows, scroll to switch, right-click for settings. The tray holds the calendar, player and secondary controls.

If your Omarchy layout includes **Agents**, OmaFloat places it on the right side of the bar before Bluetooth. Click it to check AI usage and limits. Your provider settings stay intact.

Press Super+Space and select **Apps** to open [Launchpad](https://github.com/AndyWeiBoan/omarchy-launchpad). Type to filter, Tab to change page, Enter to open. You can still search for apps directly in the Omarchy menu. Disabling or removing OmaFloat restores the previous Apps action.

On install and enable, the dock inherits Omarchy's position and keeps only pinned apps with visible desktop entries. After Apps, it groups pins by browser, file manager, terminal, agents, AppFlowy, Notion, Obsidian, Inkdrop, email, Element and Discord. Other pins follow in their original order. Omarchy's own pins stay unchanged.

The dock hides while the workspace has windows and comes back when the pointer touches its edge. It stays out on an empty workspace, unless Omarchy's dock is set to `hidden`; `always` does not keep it on screen. With the dock `off`, Omarchy's minimize command is unavailable too.

OmaWidgets starts with a 24-hour clock showing hours and minutes in the top-right grid. Compact tile sizes and column counts adapt to the shortest active screen. The portable [plugin settings](profile/plugin-settings.json) cover the bar, dock, global menu, Spaces, OmaWidgets, calendar and trackpad. Personal paths, pinned apps and extra time zones stay local.

Alt+Tab switches apps and Alt+\` switches windows of the same app.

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

- **Build failed or rollback finished.** Fix the reported error and repeat the install command. The installer checks cached builds in `${XDG_STATE_HOME:-$HOME/.local/state}/omafloat/build-cache/` and prints `Reusing` for each valid component. It downloads and validates shell plugins on every install.
- **Installation interrupted or recovery needed.** From the checkout, run `./omafloat --uninstall` to restore the previous setup. If you recovered from a TTY, log back into Omarchy before retrying.
- **The top bar disappeared.** Run `omarchy toggle bar off` to clear Omarchy's hide-bar setting. This brings the global menu and widgets back without reinstalling the profile.

State lives in `${XDG_STATE_HOME:-$HOME/.local/state}/omafloat`. `active.json` names the current `backup-*` folder, which holds the inventory, the manifest used and your previous files in `before/`.

`~/.config/hypr/monitors.lua` is never overwritten on rollback; if it changed since install, you are told where the original is. Removed profile settings are kept in `after/` so you can recover later edits. They may contain personal data and take up space. Rollback covers the paths listed by `--dry-run`. It does not revert system packages, accounts, app data, caches or changes a plugin made elsewhere. Without IPC, files are restored and you need to restart the session.

If `plugins.lock` and `integrations.lock` are unchanged, run `--disable`, switch to the new tag and run `--enable`. To upgrade to a release that changes `plugins.lock` or `integrations.lock`, uninstall from your current checkout first. Run `git fetch --tags`, then `git switch --detach TAG` with the tag from the [release page](https://github.com/KitsuneForgering/OmaFloat/releases). Preview the new install and use the same optional integrations you selected before.

## Development

```bash
python3 -B -m unittest discover -s tests -v
```

Design notes are in [docs/](docs/), in Portuguese.

## License

[MIT](LICENSE). Third-party plugins and tools are downloaded from their own repositories and keep their own licenses.
