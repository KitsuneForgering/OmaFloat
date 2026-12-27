"""Optional desktop tools. Never load these as Hyprland or shell plugins."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
SERVICES = {
    "xembsni": [],
    "wl-clip-persist": ["--clipboard", "regular", "--selection-size-limit", "16777216",
                        "--all-mime-type-regex", "^(?!x-kde-passwordManagerHint).+"],
}


class Tool(NamedTuple):
    name: str
    method: str
    binary: str
    url: str
    rev: str


def catalog():
    result = {}
    for line in (ROOT / "integrations.lock").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        tool = Tool(*line.split())
        if (not re.fullmatch(r"https://(github\.com|codeberg\.org)/[\w.-]+/[\w.-]+", tool.url)
                or not re.fullmatch(r"[a-f0-9]{40}", tool.rev)
                or not all(re.fullmatch(r"[a-z][\w.-]*", s) for s in (tool.name, tool.binary))
                or tool.name in result):
            raise ValueError(f"Invalid integration: {line}")
        result[tool.name] = tool
    return result


def local(tool):
    if tool.name == "gtk-nocsd":
        for lib in ("/usr/lib/libgtk-nocsd.so.0", "/usr/local/lib/libgtk-nocsd.so.0",
                    "/usr/local/lib64/libgtk-nocsd.so.0", "/usr/lib/libgtk-nocsd.so"):
            if Path(lib).is_file():
                return lib
        return None
    if tool.name == "pipeasio":
        return next((shutil.which(cmd) for cmd in ("pipeasio-settings", "pipeasio-manage",
                                                    "pipeasio-register") if shutil.which(cmd)), None)
    found = shutil.which(tool.binary)
    if not found and tool.name == "yabridge":
        found = shutil.which(str(Path.home() / ".local/share/yabridge/yabridgectl"))
    if not found and tool.name == "xwaylandvideobridge" and shutil.which("flatpak"):
        if subprocess.run(["flatpak", "info", "org.kde.xwaylandvideobridge"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            return "flatpak"
    return found


def plan(names, strict=True):
    tools = catalog()
    output = {}
    for name in names:
        if name not in tools:
            raise ValueError(f"Unknown integration: {name}. Available integrations: {', '.join(tools)}")
        tool = tools[name]
        binary = local(tool)
        if strict and not binary and tool.method == "system":
            raise RuntimeError(f"Install {name} separately. See README.md.")
        output[name] = binary
    return output


def prepare(selected, stage, checkout, cache):
    profile = stage / "profile"
    bindir = profile / "bin"
    bindir.mkdir()
    tools = catalog()
    for name, existing in selected.items():
        if existing:
            continue
        tool = tools[name]
        outputs = ["bin/" + tool.binary]
        dest = bindir / tool.binary
        if tool.method == "wine":
            outputs = ["picker/bin/wine-native-picker", "picker/bin/portal-file-chooser",
                       "picker/private/layer/README"]
            for arch in ("i386-windows", "x86_64-windows"):
                outputs.extend([f"picker/private/{arch}/comdlgwo.dll",
                                f"picker/build/relay/{arch}/comdlg32.dll"])
            dest.symlink_to("../picker/bin/wine-native-picker")
        component = cache.component(name, tool.method, tool.url, tool.rev, outputs, optional=True)
        if component.reuse():
            continue
        src = stage / ("optional-" + name)
        checkout(src, tool.url, tool.rev)
        if tool.method == "cargo":
            target = stage / "target"
            subprocess.run(["cargo", "build", "--locked", "--release", "-j2", "--manifest-path",
                            src / "Cargo.toml", "--target-dir", target, "--bin", tool.binary], check=True)
            shutil.copy2(target / "release" / tool.binary, dest)
        elif tool.method == "make":
            subprocess.run(["make", "build"], cwd=src, check=True)
            shutil.copy2(src / tool.binary, dest)
        elif tool.method == "script":
            shutil.copy2(src / tool.binary, dest)
        elif tool.method == "wine":
            subprocess.run(["sh", "build.sh"], cwd=src, check=True)
            for part in ("bin", "private", "build/relay"):
                shutil.copytree(src / part, profile / "picker" / part)
        elif tool.method == "kde":
            subprocess.run(["cmake", "-B", "build", "-DCMAKE_BUILD_TYPE=Release"], cwd=src, check=True)
            subprocess.run(["cmake", "--build", "build", "-j2"], cwd=src, check=True)
            binary, = (p for p in (src / "build").rglob(tool.binary) if p.is_file())
            shutil.copy2(binary, dest)
        else:
            raise ValueError(tool.method)
        if not dest.is_file() or not os.access(dest, os.X_OK):
            raise RuntimeError(f"Failed to prepare {tool.name}")
        component.save()
    (profile / "tools.json").write_text(json.dumps(selected, indent=2) + "\n")
    if SERVICES.keys() & selected.keys():
        (profile / "service-id").write_text(secrets.token_hex(8))


def installed(root):
    path = root / "tools.json"
    return json.loads(path.read_text()) if path.exists() else {}


def resolve(root, name, selected):
    tool = catalog().get(name)
    if not tool:
        raise ValueError(f"Unknown tool: {name}")
    if name in selected:
        return selected[name] or str(root / "bin" / tool.binary)
    binary = local(tool)
    if not binary:
        raise RuntimeError(f"{name} is unavailable. Run omafloat --dry-run --with {name}.")
    return binary


def execute(root, name, args):
    binary = resolve(root, name, installed(root))
    env = os.environ.copy()
    if name == "gtk-nocsd":
        if not args:
            raise ValueError("Specify a GTK application.")
        env["LD_PRELOAD"] = os.pathsep.join(filter(None, [binary, env.get("LD_PRELOAD")]))
        command = args
    elif name == "ripdrag":
        command = [binary, *(["-x", "--", *args] if args else ["--target", "--keep", "--resizable"])]
    elif name == "xwaylandvideobridge" and binary == "flatpak":
        command = ["flatpak", "run", "org.kde.xwaylandvideobridge", *args]
    elif name == "yabridge":
        command = [binary, *(args or ["status"])]
    elif name == "pipeasio":
        if len(args) == 2 and args[0] == "register":
            prefix = Path(args[1]).expanduser().resolve()
            if not (prefix / "system.reg").is_file():
                raise ValueError("Specify an initialized Wine prefix.")
            env["WINEPREFIX"] = str(prefix)
            command = ["pipeasio-register"]
        elif not args and Path(binary).name == "pipeasio-settings":
            command = [binary]
        elif not args and Path(binary).name == "pipeasio-manage":
            command = [binary, "--json", "list"]
        else:
            raise ValueError("To register the driver, run omafloat --tool pipeasio register PREFIX_PATH.")
    else:
        command = [binary, *(args or SERVICES.get(name, []))]
    os.execvpe(command[0], command, env)


def services(root, start):
    selected = installed(root)
    for name in SERVICES.keys() & selected.keys():
        identity = (root / "service-id").read_text()
        unit = f"omafloat-{name}-{identity}.service"
        if not start:
            subprocess.run(["systemctl", "--user", "stop", unit], stderr=subprocess.DEVNULL, timeout=10)
            continue
        status = subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", name],
                                stdout=subprocess.DEVNULL).returncode
        if status == 0:
            continue
        if status != 1:
            raise RuntimeError(f"Could not check whether {name} is running.")
        subprocess.run(["systemd-run", "--user", "--collect", "--unit", unit,
                        "--property=PartOf=graphical-session.target", "--property=Type=exec",
                        resolve(root, name, selected), *SERVICES[name]], check=True, timeout=15)


def registrations(root, data, selected, protocols):
    result = {}
    if "dethumb" in selected and not any((p / "thumbnailers/dethumb.thumbnailer").exists()
                                         for p in (data, Path("/usr/share"), Path("/usr/local/share"))):
        command = desktop_path(resolve(root, "dethumb", selected))
        result[data / "thumbnailers/omafloat-dethumb.thumbnailer"] = (
            f'[Thumbnailer Entry]\nTryExec={command}\nExec="{command}" %i %o %s\n'
            'MimeType=application/x-desktop;application/x-ms-dos-executable;application/x-dosexec;'
            'application/vnd.microsoft.portable-executable;application/x-msdownload;\n')
    for pair in protocols:
        scheme, sep, app = pair.partition("=")
        if (not sep or not re.fullmatch(r"[a-z][a-z0-9+.-]*", scheme)
                or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", app)):
            raise ValueError("Use --heroic-protocol SCHEME=ID.")
        if not (Path.home() / ".config/heroic/GamesConfig" / f"{app}.json").is_file():
            raise ValueError(f"Heroic application not found: {app}")
        path = data / "applications" / f"omafloat-heroic-{scheme}.desktop"
        if path in result:
            raise ValueError(f"Duplicate protocol: {scheme}")
        command = desktop_path(resolve(root, "heroic", selected))
        result[path] = (
            f'[Desktop Entry]\nType=Application\nName=Heroic ({scheme})\nNoDisplay=true\n'
            f'Exec="{command}" {app} %u\nMimeType=x-scheme-handler/{scheme};\n')
    for path in result:
        if os.path.lexists(path):
            raise RuntimeError(f"Registration already exists: {path}")
    return result


def desktop_path(command):
    if not os.path.isabs(command) or any(c in command for c in '"\\`$%\r\n'):
        raise ValueError(f"Invalid path for the desktop entry's Exec field: {command}")
    return command


if __name__ == "__main__":
    if sys.argv[1:] == ["--startup"]:
        services(ROOT, True)
    else:
        execute(ROOT, sys.argv[1], sys.argv[2:])
