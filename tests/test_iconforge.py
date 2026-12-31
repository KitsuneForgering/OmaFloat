import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FORGE = ROOT / "profile/iconforge.py"
SIMPLE = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><path fill="#001122" d="M1 1L39 1L20 39Z"/></svg>'
COMPLEX = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><circle cx="16" cy="16" r="14" fill="red"/><circle cx="16" cy="16" r="7" fill="white"/></svg>'


class IconForgeTest(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.home = Path(tmp)
        self.enterContext(patch.dict(os.environ, HOME=tmp, XDG_CACHE_HOME=tmp + "/cache",
                                     XDG_DATA_HOME=tmp + "/data", XDG_DATA_DIRS=tmp + "/system"))
        self.forge = runpy.run_path(str(FORGE))["sync"].__globals__

    def test_geometry_only(self):
        convert = self.forge["simple_paths"]
        output = convert(SIMPLE)
        self.assertIn(b"M1 1L39 1L20 39Z", output)
        self.assertIn(b"{{ icon_main }}", output)
        self.assertIsNone(convert(COMPLEX))
        self.assertIsNone(convert(SIMPLE.replace(b"#001122", b"url(file:///etc/hosts)")))
        self.assertIsNone(convert(SIMPLE.replace(b"<path", b'<path onclick="test()"')))

    def test_priority_and_explicit_paths(self):
        self.forge["ROOT"] = self.home / "stock"
        for folder, name in (("stock/icons/papercraft", "official.svg.tpl"),
                             (".config/omarchy/icons/papercraft", "user.svg"),
                             ("data/icons/hicolor/32x32/apps", "custom.png")):
            path = self.home / folder / name
            path.parent.mkdir(parents=True)
            path.touch()
        self.forge["entries"] = lambda: [(s, s) for s in ("official", "user", "custom", "/tmp/my.png", "../x")]
        with patch("subprocess.check_output", return_value="papercraft"):
            result = {row["name"]: row["status"] for row in self.forge["audit"]()}
        self.assertEqual(result, {"official": "official", "user": "custom", "custom": "custom",
                                  "/tmp/my.png": "explicit", "../x": "explicit"})
        self.assertFalse(self.forge["CACHE"].exists())
        with patch("subprocess.check_output", return_value="original"):
            self.assertTrue(all(r["status"] == "inactive" for r in self.forge["sync"]()))
        self.assertEqual(json.loads((self.forge["CACHE"] / "index.json").read_text())["icons"], {})

    @unittest.skipUnless(shutil.which("omarchy") and shutil.which("cc") and shutil.which("rsvg-convert"),
                         "Omarchy and the native icon build tools are required")
    def test_convert_cache_recolor_and_remove(self):
        f = self.forge
        f["build"](self.home)
        binary = self.home / "iconforge"
        f["HERE"] = self.home
        shutil.copyfile(FORGE.with_suffix(".c"), self.home / "iconforge.c")
        self.assertNotEqual(subprocess.run([binary], input=b"not a drawing").returncode, 0)
        svg = self.home / "drawing.svg"
        svg.write_bytes(COMPLEX)
        png = self.home / "drawing.png"
        subprocess.run(["rsvg-convert", "-o", png, svg], check=True)
        current = f["CURRENT"] / "theme"
        current.mkdir(parents=True)
        rows = [dict(name=path.suffix[1:], path=str(path), status="candidate") for path in (svg, png)]
        f["audit"] = lambda: [dict(row) for row in rows]
        def render(theme):
            shutil.copyfile(f["ROOT"] / "themes" / theme / "colors.toml", current / "colors.toml")
            self.assertTrue(all(r["status"] == "generated" for r in f["sync"]()))
            mapping = json.loads((f["CACHE"] / "index.json").read_text())["icons"]
            for name in mapping.values():
                rendered = (f["CACHE"] / name).read_bytes()
                self.assertNotIn(b"{{", rendered)
                self.assertGreaterEqual(len(list(ET.fromstring(rendered).iter("{http://www.w3.org/2000/svg}path"))), 2)
            return mapping
        first = render("catppuccin")
        self.assertEqual(set(first), {"png", "svg"})
        with patch("subprocess.run", side_effect=AssertionError("unexpected cold cache")):
            self.assertEqual(render("catppuccin"), first)
        second = render("catppuccin-latte")
        self.assertNotEqual(first, second)
        self.assertNotEqual((f["CACHE"] / first["svg"]).read_bytes(), (f["CACHE"] / second["svg"]).read_bytes())
        rows.clear()
        f["sync"]()
        self.assertEqual(json.loads((f["CACHE"] / "index.json").read_text())["icons"], {})
