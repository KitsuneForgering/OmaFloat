# Changelog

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
