#!/usr/bin/env python3
"""One-shot actions shared by the dock, the switcher and touchpad gestures."""

import json
import re
import subprocess
import sys

from native import ctl


def app(client):
    return client.get("initialClass") or client.get("class") or client["address"]


def dispatch(window, action, args=""):
    address = window["address"]
    if not re.fullmatch(r"0x[0-9a-fA-F]+", address):
        raise ValueError("Endereço de janela inválido")
    result = ctl("dispatch", f'hl.dsp.{action}({{ {args}window = "address:{address}" }})')
    if result != "ok":
        raise RuntimeError(result)


def move(window, dest):
    dispatch(window, "window.move", f'workspace = "{dest}", follow = false, ')


def park(window, reason):
    ws = window["workspace"]["id"]
    if ws <= 0 or window.get("pinned"):
        return
    # Workspace names carry the origin across shell reloads, without a daemon.
    move(window, f"special:omafloat-{reason}-{ws}")


def restore(window, minimized=False, here=False):
    ws = window["workspace"]["name"]
    origin = re.fullmatch(r"special:omafloat-(?:hide|desktop)-([1-9]\d*)", ws)
    if origin:
        move(window, origin[1])
    elif minimized and ws == "special:minimized":
        tags = [tag for tag in window.get("tags", [])
                if re.fullmatch(r"omarchy-minimized-from-[1-9]\d*", tag)]
        origin = tags[0].rsplit("-", 1)[1] if tags else None
        # One window brought back comes to the user, as with the native dock.
        current = json.loads(ctl("-j", "activeworkspace"))["id"] if here or not origin else 0
        dest = current if current > 0 else origin
        if dest:
            move(window, dest)
            for tag in tags:
                dispatch(window, "window.tag", f'tag = "-{tag}", ')


def perform(action, windows, address=None):
    if action == "shelf":
        import integrations
        try:
            integrations.execute(integrations.ROOT, "ripdrag", [])
        except (RuntimeError, OSError) as error:
            subprocess.run(["notify-send", "OmaFloat", str(error)])
        return
    if action == "focus":
        subprocess.run(["omarchy-shell", "notify-center", "dnd", "toggle"], check=True)
        return
    if action == "restore-all":
        for window in windows:
            restore(window)
        return
    if action == "desktop":
        visible = {m["activeWorkspace"]["id"] for m in json.loads(ctl("-j", "monitors"))}
        parked = [w for w in windows if w["workspace"]["name"].startswith("special:omafloat-desktop-")]
        if parked:
            for window in parked:
                restore(window)
        else:
            for window in windows:
                if window["workspace"]["id"] in visible:
                    park(window, "desktop")
        return

    target = next((w for w in windows if w["address"] == address), None)
    if not target:
        return
    group = [w for w in windows if app(w) == app(target)]
    if action == "close":
        dispatch(target, "window.close")
    elif action == "minimize":
        subprocess.run(["omarchy-hyprland-window-minimize", address], check=True)
    elif action == "hide":
        for window in group:
            park(window, "hide")
    elif action in ("activate", "show-all"):
        for window in group:
            if action == "show-all" or window["workspace"]["name"].startswith("special:omafloat-hide-"):
                restore(window, minimized=action == "show-all")
        if action == "activate" and not target["workspace"]["name"].startswith("special:omafloat-hide-"):
            restore(target, minimized=True, here=True)
        dispatch(target, "focus")
        # Focus alone can leave a floating window under the others.
        if target.get("floating"):
            dispatch(target, "window.alter_zorder", 'mode = "top", ')
    elif action == "quit":
        # Request a native quit only when the application advertises it.
        identity = app(target)
        if re.fullmatch(r"[A-Za-z_][\w-]*(?:\.[\w-]+)+", identity):
            actions = subprocess.run(["gapplication", "list-actions", identity],
                                     text=True, capture_output=True, timeout=4)
            if "quit" in actions.stdout.splitlines():
                subprocess.run(["gapplication", "action", identity, "quit"], check=True)
                return
        subprocess.run(["notify-send", "OmaFloat", "Use Sair no menu deste aplicativo."])
    else:
        raise ValueError(action)


if __name__ == "__main__":
    perform(sys.argv[1], json.loads(ctl("-j", "clients")), *sys.argv[2:])
