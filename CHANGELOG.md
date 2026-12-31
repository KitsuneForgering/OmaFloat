# Changelog

## Unreleased

- Added `--reinstall-all` to restore Omarchy and install all integrations in one run without a reboot prompt.

- Iconforge adds local, theme-aware fallbacks for missing Papercraft application icons. Check coverage with `--icons-audit`, refresh with `--icons-sync` and read the last result with `--icons-report`.

- App icons across the profile now use the Omarchy icon set and refresh when its artwork changes.

- The island keeps routine updates compact, timers leave focus alone, and dock icons stay in place on launch. Passive low-urgency notifications go to history. New desktop clocks omit seconds.

- Dynamic Island follows Omarchy's popup palette unless you choose an appearance. The app grid uses the shell menu's colors and selection. Both read the shell font and motion preference.

- Dock previews now use the same restore and focus action as Alt+Tab, without first sending a separate unminimize request.

- The dock and shortcut list use Apps for the app grid, and the search shortcut is labeled Search.
- Third-party shell plugins follow the Omarchy theme again. Qt 6.12 added `QtQuick.Color`, which hid the theme's `Color` in their files. The installer now qualifies those reads in the staged copies.
- The notification center and its popups use Omarchy's notification surface, borders, corners and type. The panel has All and Unread filters, day sections and keyboard navigation (arrows, Enter, X, D, M, U, S). The stacked view is gone.
- The Alt+Tab switcher takes its colors, corners and font from the theme.
- Unfocused window titles are at least 70% opaque, and more on themes where that is needed for a 4.5:1 contrast. They were 50%.
- To apply the plugin changes, run `--uninstall` and then `--install` with your previous optional integrations. `--enable` reuses the old plugin copies.

- Plugin defaults now live in `profile/plugin-settings.json`. The desktop starts with a 24-hour clock with seconds. Re-enabling the profile restores local Spaces and OmaWidgets settings and recalculates compact tile sizes.
- Super+F now fills the monitor in floating mode. Confined Floats previously limited the window to 99% of the usable area. Hyprland now handles fullscreen and maximized sizes directly.
- The built-in Agents widget stays visible on the right side of the bar when present in the original layout. OmaFloat preserves its settings.

## 0.1.3 - 2026-12-27

### Fixed

- Workspace numbering now follows the active screens. A single screen (laptop alone, clamshell or mirrored) uses 1-10 and a second extended screen uses 11-20. Before, Omarchy tied each block to a physical monitor, so a laptop or an external monitor on its own could start at 11. Disabling or uninstalling restores the previous numbering.

Tested in a simulation. The same numbering logic was also run by hand in a live session with the laptop screen only; installing it through OmaFloat has not been tried live. Clamshell, mirrored and extended setups have not been tried with a monitor connected. In the simulation, windows from the external monitor moved to the laptop after a round trip through clamshell.

To upgrade, run `--disable` with your current checkout, switch to `v0.1.3` and run `--enable`. No rebuild is needed.

## 0.1.2 - 2026-12-27

### Documentation

- The installation guide now checks out the release tag and separates the preview from activation.
- The shortcut guide shows how to open Launchpad from the Omarchy menu or directly from the keyboard.
- Recovery instructions distinguish failed builds from interrupted installs and explain when a working graphical session is required.

The installer and desktop profile are unchanged from 0.1.1. Existing users can keep their current installation.

## 0.1.1 - 2026-12-27

### Fixed

- Installing or re-enabling OmaFloat now shows a hidden Omarchy bar so the global menu, Spaces and other widgets are visible. Disabling, uninstalling or rolling back restores the previous hidden state.
- Super+Space → Apps now opens Launchpad while OmaFloat is active. The menu previously called the disabled Omarchy dock. App search still works, and deactivation restores the previous Apps action.

## 0.1.0 - 2026-12-27

First release.

- Floating-window profile for Omarchy 4.6.3 with title bars, dock, global menu and keyboard snapping.
- Super+L switches the workspaces between floating and tiling.
- Spaces workspace indicator, Launchpad and ten optional integrations.
- `--install`, `--disable`, `--enable` and `--uninstall`, with a backup of the previous setup.
- The dock hides while the workspace has windows and comes back at the screen edge.

Known issues are listed in the README.
