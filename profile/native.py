#!/usr/bin/env python3
"""Load only the modules built for this exact compositor ABI."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def ctl(*args):
    return subprocess.check_output(["hyprctl", *args], text=True, timeout=15).strip()


def modules():
    return {p["name"].lower(): p for p in json.loads(ctl("-j", "plugin", "list"))}


def version():
    return json.loads(ctl("-j", "version"))


def effects_mode(store):
    if (store / "reduced-effects").exists():
        return "reduced"
    return "full" if (store / "full-effects").exists() else "standard"


def load(root=ROOT, *, glass_only=False):
    spec = json.loads((root / "abi.json").read_text())
    current = version()
    if current.get("dirty") or current.get("abiHash") != spec["abi"]:
        raise RuntimeError("The Hyprland ABI has changed. Reinstall the profile before loading modules.")
    state = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state")
    # Avoid installing render hooks at all unless explicitly requested.
    glass = glass_only or effects_mode(state / "omafloat") == "full"
    loaded = []
    try:
        for name in spec["modules"]:
            if (name == "hyprglass" and not glass) or (glass_only and name != "hyprglass"):
                continue
            path = root / (name + ".so")
            if name in modules():
                raise RuntimeError(f"Module already loaded outside OmaFloat: {name}")
            result = ctl("plugin", "load", str(path))
            loaded.append(path)
            plugin = modules().get(name)
            if not plugin or "paused" in plugin.get("description", "").lower():
                raise RuntimeError(f"Failed to load {name}: {result} {plugin}")
    except BaseException:
        for path in reversed(loaded):
            subprocess.run(["hyprctl", "plugin", "unload", str(path)], timeout=15)
        raise


def set_glass(root, enabled):
    """Return whether we changed the live compositor, for rollback."""
    if "hyprglass" not in json.loads((root / "abi.json").read_text())["modules"]:
        return False
    present = "hyprglass" in modules()
    if enabled == present:
        return False
    if enabled:
        load(root, glass_only=True)
    else:
        result = ctl("plugin", "unload", str(root / "hyprglass.so"))
        if "hyprglass" in modules():
            raise RuntimeError(f"Failed to unload HyprGlass: {result}")
    return True


if __name__ == "__main__":
    try:
        load()
        ctl("reload")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        subprocess.run(["notify-send", "OmaFloat", str(error)])
        sys.exit(1)
