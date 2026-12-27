"""Global layout selection. Only Super+L invokes this helper."""
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from native import ctl

FLOATING = 'o.workspace_mode({ default = "floating" })\n'
TILING = 'o.workspace_mode({ default = "dwindle" })\n'
# Only Omarchy's Appearance > Workspace Layout menu writes this value.
SCROLLING = 'o.workspace_mode({ default = "scrolling" })\n'


def overrides(default):
    if default.parent.is_symlink():
        raise RuntimeError(f"The layout directory is a symlink: {default.parent}")
    paths = sorted(p for p in default.parent.glob("*.lua")
                   if re.fullmatch(r"[1-9][0-9]*", p.stem))
    for path in paths:
        if path.is_symlink() or not path.is_file():
            raise RuntimeError(f"Cannot manage layout: {path}")
    return paths


def archive_overrides(default, after):
    paths = overrides(default)
    if not paths:
        return None
    after.mkdir(exist_ok=True)
    archive = Path(tempfile.mkdtemp(prefix="layouts-", dir=after))
    for path in paths:
        shutil.copy2(path, archive / path.name)
    for path in paths:
        path.unlink()
    return archive


def replace(path, value):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        f.write(value)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def toggle(state):
    store = state / "omafloat"
    with (store / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = json.loads((store / "active.json").read_text())
        if marker["phase"] != "installed":
            raise RuntimeError("The profile is unavailable during installation or recovery.")
        default = state / "omarchy/workspace-layouts/default.lua"
        if default.is_symlink():
            raise RuntimeError("The layout file was replaced with a symlink.")
        previous = default.read_text()
        if previous not in (FLOATING, TILING, SCROLLING):
            raise RuntimeError("The global layout was changed outside OmaFloat. Check default.lua.")
        target = TILING if previous == FLOATING else FLOATING
        archive = archive_overrides(default, store / marker["folder"] / "after")
        try:
            replace(default, target)
            ctl("reload")
            errors = list(filter(None, json.loads(ctl("-j", "configerrors"))))
            if errors:
                raise RuntimeError("\n".join(errors))
        except BaseException:
            if archive:
                for path in archive.iterdir():
                    shutil.copy2(path, default.parent / path.name)
            replace(default, previous)
            ctl("reload")
            raise
    return "Floating" if target == FLOATING else "Tiling"


if __name__ == "__main__":
    try:
        message = toggle(Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state"))
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        message = f"Failed to switch layouts: {exc}"
    subprocess.run(["notify-send", "OmaFloat", message])
