#!/usr/bin/env python3
"""Load only the modules built for this exact compositor ABI."""

import json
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


def load(root=ROOT):
    spec = json.loads((root / "abi.json").read_text())
    current = version()
    if current.get("dirty") or current.get("abiHash") != spec["abi"]:
        raise RuntimeError("ABI do Hyprland mudou. Reinstale o perfil antes de carregar os módulos.")
    loaded = []
    try:
        for name in spec["modules"]:
            path = root / (name + ".so")
            if name in modules():
                raise RuntimeError(f"Módulo já carregado por outro mecanismo: {name}")
            result = ctl("plugin", "load", str(path))
            loaded.append(path)
            plugin = modules().get(name)
            if not plugin or "paused" in plugin.get("description", "").lower():
                raise RuntimeError(f"Falha ao carregar {name}: {result} {plugin}")
    except BaseException:
        for path in reversed(loaded):
            subprocess.run(["hyprctl", "plugin", "unload", str(path)], timeout=15)
        raise


if __name__ == "__main__":
    try:
        load()
        ctl("reload")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        subprocess.run(["notify-send", "OmaFloat", str(error)])
        sys.exit(1)
