"""Generate private Papercraft fallbacks without changing the user's icon set."""
import collections
import fcntl
import hashlib
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
HOME = Path.home()
CURRENT = HOME / ".local/state/omarchy/current"
CACHE = Path(os.getenv("XDG_CACHE_HOME") or HOME / ".cache") / "omafloat/iconforge"
DATA = Path(os.getenv("XDG_DATA_HOME") or HOME / ".local/share")
ROOT = Path(os.getenv("OMARCHY_PATH") or "/usr/share/omarchy")
MAX_SIZE = 8 * 1024 * 1024
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,199}")


def build(folder):
    flags = subprocess.check_output(
        ["pkg-config", "--cflags", "--libs", "librsvg-2.0", "cairo", "libpng"], text=True)
    subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", HERE / "iconforge.c",
                    "-o", folder / "iconforge", *flags.split(), "-lm"], check=True)


def entries():
    from gi.repository import Gio
    for app in Gio.AppInfo.get_all():
        if app.should_show() and isinstance(app, Gio.DesktopAppInfo):
            yield app.get_id(), app.get_string("Icon") or ""


@lru_cache(maxsize=1)
def system_theme():
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk
    theme = Gtk.IconTheme.new()
    theme.set_theme_name("Adwaita")
    return theme


def source(name):
    # Desktop entries are data. Never open arbitrary absolute paths from them.
    if not NAME.fullmatch(name):
        return None
    roots = [Path(d) for d in (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
             if d.startswith("/")]
    for root in roots:
        for size in ("scalable", "256x256", "512x512", "128x128", "96x96", "64x64", "48x48", "32x32"):
            for ext in ("svg", "png"):
                path = root / "icons/hicolor" / size / "apps" / f"{name}.{ext}"
                if path.is_file():
                    return path
        for ext in ("svg", "png"):
            path = root / "pixmaps" / f"{name}.{ext}"
            if path.is_file():
                return path
    theme = system_theme()
    if theme.has_icon(name):
        file = theme.lookup_icon(name, None, 128, 1, 0, 0).get_file()
        if file and file.get_path():
            path = Path(file.get_path())
            if path.is_relative_to("/usr/share/icons") and path.suffix in (".png", ".svg"):
                return path
    return None


def audit():
    active = subprocess.check_output(["omarchy", "icons", "current", "--id"], text=True).strip()
    user = HOME / ".config/omarchy/icons/papercraft"
    stock = ROOT / "icons/papercraft"
    local = DATA / "icons/hicolor"
    overrides = {p.stem for p in local.glob("*/apps/*") if p.is_file() and
                 not (p.is_symlink() and p.resolve().parent == CURRENT / "icons")}
    result = []
    for app, name in sorted(entries()):
        path = None
        if active != "papercraft":
            status = "inactive"
        elif not NAME.fullmatch(name):
            status = "explicit" if name else "missing"
        elif name in overrides or any((user / (name + s)).is_file() for s in (".svg", ".svg.tpl")):
            status = "custom"
        elif any((stock / (name + s)).is_file() for s in (".svg", ".svg.tpl")):
            status = "official"
        else:
            path = source(name)
            status = "candidate" if path else "missing"
        result.append(dict(app=app, name=name, status=status, path=str(path) if path else ""))
    return result


def publish(path, data):
    if path.is_file() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def simple_paths(data):
    """Keep flat one- and two-tone SVG paths at their original precision."""
    if len(data) > 256_000 or b"<svg" not in data or b"<!" in data or b"\0" in data:
        return None
    try:
        svg = ET.fromstring(data.decode("utf-8"))
    except (ET.ParseError, UnicodeError):
        return None
    ns = "{http://www.w3.org/2000/svg}"
    view = svg.get("viewBox", "")
    if (svg.tag != ns + "svg" or not len(svg) or
            not re.fullmatch(r"0 0 [1-9]\d{0,4} [1-9]\d{0,4}", view) or
            set(svg.attrib) - {"width", "height", "viewBox", "fill", "version"}):
        return None
    colors = {}
    for path in svg:
        if (path.tag != ns + "path" or len(path) or
                set(path.attrib) - {"d", "fill", "fill-rule", "clip-rule"} or
                not re.fullmatch(r"[Mm][MLHVCSQTAZmlhvcsqtazEe0-9.,+\s-]+", path.get("d", ""))):
            return None
        value = path.get("fill", svg.get("fill", "black")).lower()
        value = {"white": "#ffffff", "black": "#000000"}.get(value, value)
        if not re.fullmatch("#[a-f0-9]{6}", value):
            return None
        colors[value] = sum(bytes.fromhex(value[1:]))
        path.set("fill", value)
    if len(colors) > 2:
        return None
    roles = dict(zip(sorted(colors, key=colors.get), ("main", "paper")))
    out = ET.Element("svg", xmlns=ns[1:-1], width="512", height="512", viewBox=view)
    for path in svg:
        ET.SubElement(out, "path", {"d": path.get("d"),
                      "fill-rule": "evenodd" if path.get("fill-rule") == "evenodd" else "nonzero",
                      "fill": "{{ icon_" + roles[path.get("fill")] + " }}"})
    return ET.tostring(out)


def generate(rows, work):
    binary = HERE / "iconforge"
    templates = work / "templates"
    output = work / "output"
    templates.mkdir()
    output.mkdir()
    version = (HERE / "iconforge.c").read_bytes() + Path(__file__).read_bytes()
    colors = (CURRENT / "theme/colors.toml").read_bytes()
    palette = hashlib.sha256(colors + (ROOT / "bin/omarchy-theme-icon-palette").read_bytes()
                             + (ROOT / "bin/omarchy-theme-set-templates").read_bytes()).hexdigest()
    jobs = {}
    for row in rows:
        if row["status"] != "candidate" or row["name"] in jobs:
            continue
        path = Path(row["path"])
        try:
            if not path.is_file() or path.stat().st_size > MAX_SIZE:
                raise ValueError("invalid size")
            with path.open("rb") as f:
                data = f.read(MAX_SIZE + 1)
            key = hashlib.sha256(version + data).hexdigest()
            template = CACHE / (key + ".svg.tpl")
            if not template.exists():
                svg = simple_paths(data)
                if not svg:
                    if not binary.is_file():
                        build(work)
                        binary = work / "iconforge"
                    svg = subprocess.run([binary], input=data, stdout=subprocess.PIPE,
                                         timeout=4, check=True).stdout
                publish(template, svg)
            target = CACHE / (key + "-" + palette + ".svg")
            if not target.is_file():
                (templates / template.name).write_bytes(template.read_bytes())
            jobs[row["name"]] = (key, target)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            row["status"] = "failed"
            print(f"iconforge: {path.name}: {exc}", file=sys.stderr)
    if any(templates.iterdir()):
        subprocess.run(["omarchy", "theme", "set-templates", "--icons", CURRENT / "theme",
                        output, templates], check=True, timeout=30)
        if colors != (CURRENT / "theme/colors.toml").read_bytes():
            raise RuntimeError("Theme changed during rendering. Retry --icons-sync.")
    mapping = {}
    for name, (key, target) in jobs.items():
        if not target.exists():
            drawing = output / (key + ".svg")
            if not drawing.is_file() or b"{{" in drawing.read_bytes():
                continue
            publish(target, drawing.read_bytes())
        mapping[name] = target.name
    for row in rows:
        if row["status"] == "candidate":
            row["status"] = "generated" if row["name"] in mapping else "failed"
    return mapping


def sync():
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "lock").open("a") as lock, tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        fcntl.flock(lock, fcntl.LOCK_EX)
        stamp = CURRENT / "icons.revision"
        revision = stamp.read_text().strip() if stamp.is_file() else ""
        rows = audit()
        work = Path(tmp)
        mapping = generate(rows, work) if any(r["status"] == "candidate" for r in rows) else {}
        report = dict(rows=rows, icons=mapping, revision=revision)
        publish(CACHE / "index.json", json.dumps(report, sort_keys=True).encode())
        return rows


def command(action):
    if action == "audit":
        rows = audit()
    elif action == "sync":
        rows = sync()
    else:
        if not (CACHE / "index.json").is_file():
            raise RuntimeError("No icon report yet. Run --icons-sync first.")
        rows = json.loads((CACHE / "index.json").read_text())["rows"]
    for row in rows:
        print(f"{row['status']:12} {row['app']}  {row['name']}")
    print(", ".join(f"{k}={n}" for k, n in sorted(collections.Counter(r["status"] for r in rows).items())))


if __name__ == "__main__":
    sync()
