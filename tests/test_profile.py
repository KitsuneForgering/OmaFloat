import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
OMARCHY = Path(os.getenv("OMARCHY_PATH") or "/usr/share/omarchy")


class ProfileTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.enterContext(patch.dict(os.environ, HOME=tmp.name, XDG_STATE_HOME="", XDG_DATA_HOME=""))
        old_path = sys.path[:]
        self.addCleanup(setattr, sys, "path", old_path)
        self.addCleanup(os.umask, os.umask(0o077))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.m = runpy.run_path(str(ROOT / "omafloat"))["main"].__globals__
        self.m["dock_apps"] = lambda: {"firefox": []}
        self.native = self.m["native"]
        self.enterContext(patch("os.geteuid", return_value=1000))
        self.enterContext(patch.object(self.native, "modules", return_value={}))
        self.enterContext(patch.object(self.native, "ctl", return_value='[""]'))
        self.loader = self.enterContext(patch.object(self.native, "load"))
        self.files = self.m["FILES"]
        for key in ["bindings.lua", "default.lua", "hyprland.lua"]:
            self.m["write"](self.files[key], "-- user data\n")
        self.m["write"](self.files["hyprland.lua"], "-- user data\nrequire('default.hypr.omarchy')\n")
        self.m["write"](self.files["shell.json"], {
            "plugins": [{"id": "old.service"}],
            "dock": {"visibility": "always", "pinned": ["firefox"]},
            "bar": {"id": "old.bar", "layout": {"left": [{"id": "old.widget"}, {"id": "omarchy.clock"}]}},
            "disabledPlugins": ["omarchy.background"]})
        self.old = {k: p.read_bytes() for k, p in self.files.items() if p.exists()}
        self.plugins = self.m["PLUGINS"]
        self.m["write"](self.plugins / "odock/local", "old version, dirty")
        self.inventory = {"active": ["old.service"], "third_party": ["old.service"], "native": {},
                          "hyprland": {"abiHash": "test"}}
        self.packages = self.m["install_packages"]
        self.wait_shell = self.m["wait_shell"]
        self.prepare_builds = self.m["prepare"]
        self.m.update(inventory=lambda: self.inventory, preflight=Mock(), wait_shell=Mock(),
                      install_packages=Mock(),
                      run=Mock(), prepare=Mock(side_effect=self.prepare))

    def prepare(self, stage, rows, cache):
        self.m["write"](stage / "plugins/odock/local", "new")
        self.m["write"](stage / "profile/abi.json", {"modules": []})
        return [{"id": "odock", "kinds": ["panel"]},
                {"id": "test.widget", "kinds": ["service", "bar-widget"]}]

    def cli(self, *commands):
        with patch.object(sys, "argv", ["omafloat", *commands]):
            self.m["main"]()

    def menu(self, *answers, explicit=False):
        with patch.dict(self.m, interactive=lambda: True), patch("builtins.input", side_effect=answers):
            if explicit:
                self.cli("--menu")
            else:
                self.cli()

    def test_menu_preview_and_cancel_leave_no_state(self):
        with patch.dict(self.m, missing_packages=lambda groups: {}):
            self.menu("bad", "1", "2", "", "0")
        output = sys.stdout.getvalue()
        self.assertIn("Profile: not installed", output)
        self.assertIn("Enter a number", output)
        self.assertIn("No changes made", output)
        self.assertIn("Optional integrations", output)
        self.assertIn("System checks passed", output)
        for stop in (KeyboardInterrupt, EOFError):
            self.menu("3", stop, explicit=True)
        self.m["install_packages"].assert_not_called()
        self.assertFalse(self.m["STORE"].exists())
        self.check_restored()

    def test_menu_install_effects_disable_enable_uninstall(self):
        self.menu("2", "y", "")
        self.m["install_packages"].assert_called_once_with({"core"})
        self.menu("1", "0", "1", "2", "yes", explicit=True)
        self.assertEqual(self.native.effects_mode(self.m["STORE"]), "reduced")
        self.menu("2", "y")
        self.check_restored()
        self.menu("1", "y")
        self.m["prepare"].assert_called_once()
        self.menu("3", "y", "n")
        self.check_restored()

    def test_menu_selects_all_or_specific_integrations(self):
        with patch.dict(self.m, install=Mock()):
            self.menu("3", "y", "")
            names = list(self.m["integrations"].catalog())
            self.m["install"].assert_called_once_with(names, [])
            self.menu("4", "", "4", "1,99", "1, 2,1", "Y", "")
            self.m["install"].assert_called_with(names[:2], [])
            self.assertIn("Show legacy tray icons", sys.stdout.getvalue())

    def test_menu_offers_recovery_after_interruption(self):
        self.cli("--install")
        marker = self.m["ACTIVE"]
        self.m["write"](marker, dict(self.m["read"](marker), phase="applying"))
        self.menu("1", "yes", "")
        self.assertIn("recovery needed", sys.stdout.getvalue())
        self.assertNotIn("Change visual effects", sys.stdout.getvalue())
        self.check_restored()

    def test_menu_requires_terminal_and_rejects_extra_flags(self):
        with patch("builtins.input") as prompt, contextlib.redirect_stderr(io.StringIO()) as errors:
            self.cli()
            self.assertIn("--menu", sys.stdout.getvalue())
            for args in (("--menu",), ("--menu", "--dry-run"), ("--menu", "--install")):
                with self.assertRaises(SystemExit) as exc:
                    self.cli(*args)
                self.assertEqual(exc.exception.code, 2)
            self.assertIn("requires an interactive terminal", errors.getvalue())
            prompt.assert_not_called()
        self.assertFalse(self.m["STORE"].exists())

    def test_global_layout_and_rollback(self):
        layout = self.m["layout"]
        default = self.m["LAYOUT"]
        original = {n: f'o.workspace_mode({{ workspace = "{n}", mode = "dwindle" }})\n'
                    for n in (9, 10, 24)}
        for number, text in original.items():
            (default.parent / f"{number}.lua").write_text(text)
        keep = default.parent / "notes.txt"
        keep.write_text("keep")
        self.cli("--install")
        self.assertEqual(default.read_text(), layout.FLOATING)
        self.assertEqual(layout.overrides(default), [])
        with patch.object(layout, "ctl", return_value='[""]'):
            layout.toggle(self.m["STATE"])
            self.assertEqual(default.read_text(), layout.TILING)
            self.cli("--install")
            self.assertEqual(default.read_text(), layout.TILING)
            layout.toggle(self.m["STATE"])
            self.assertEqual(default.read_text(), layout.FLOATING)
        (default.parent / "11.lua").write_text("new")
        self.cli("--uninstall")
        self.check_restored()
        self.assertEqual(keep.read_text(), "keep")
        self.assertEqual({int(p.stem): p.read_text() for p in layout.overrides(default)}, original)
        self.assertEqual(next(self.m["STORE"].glob("backup-*/after/layouts-*/11.lua")).read_text(), "new")

    @unittest.skipUnless(shutil.which("lua") and (OMARCHY / "default/hypr/monitor-workspaces.lua").is_file(),
                         "Lua and Omarchy are required to test workspace numbering")
    def test_lua_numbering_follows_active_screens(self):
        script = r"""
        package.path=arg[2].."/?.lua;"..package.path
        local mons, wss, active = {}, {}, nil
        local function ws(id) for _,w in ipairs(wss) do if w.id==id then return w end end end
        local function mon(n) for _,m in ipairs(mons) do if m.name==n then return m end end end
        local function add(id,m,win) local w={id=id,name=tostring(id),monitor=m,windows=win or 0}; wss[#wss+1]=w; return w end
        local noop=function(k) return function(a) return {k,a} end end
        o={bind_expressions={},shell_quote=function(s) return s end}
        hl={get_monitors=function() return mons end,get_workspaces=function() return wss end,get_workspace=ws,get_monitor=mon,
         get_active_window=function() end,get_active_monitor=function() return active end,on=function() end,timer=function() end,
         dispatch=function(d) local k,a=d[1],d[2]
          if k=="id" then ws(tonumber(a.workspace)).id=a.id
          elseif k=="move" then ws(tonumber(a.workspace)).monitor=mon(a.monitor)
          elseif k=="focus" and a.workspace then local id=tonumber(a.workspace); active.active_workspace=ws(id) or add(id,active)
          elseif k=="focus" then active=mon(a.monitor) end end,
         dsp={focus=noop("focus"),workspace={move=noop("move"),change_id=noop("id")},window={move=noop("w")}}}
        package.loaded["default.hypr.paths"]={state_home=arg[1]}
        os.execute("mkdir -p "..arg[1].."/omarchy/monitors")
        io.open(arg[1].."/omarchy/monitors/workspaces","w"):write("0\t\tLAP\n1\t\tEXT\n")
        dofile("profile/workspaces.lua")
        assert(package.preload["default.hypr.monitor-workspaces"],"patch not applied")
        local M=require("default.hypr.monitor-workspaces")
        local function m(name,desc,id) local x={name=name,description=desc,id=id}; x.set_workspace=function(s,a) s.active_workspace=ws(tonumber(a.workspace)) end; return x end
        local function run(list,added)
         mons=list; active=list[1]
         for _,w in ipairs(wss) do local ok=false for _,x in ipairs(list) do if w.monitor==x then ok=true end end if not ok then w.monitor=list[1] end end
         for _,x in ipairs(list) do if not x.active_workspace then for _,w in ipairs(wss) do if w.monitor==x then x.active_workspace=w end end x.active_workspace=x.active_workspace or add(20+x.id,x) end end
         M.reconcile(added)
        end
        local lap,ext=m("eDP","LAP",0),m("HDMI","EXT",1)
        local function first(x) return M.workspace_id(x,1) end
        local function reset(x) x.active_workspace=nil end
        lap.active_workspace=add(1,lap,1); mons={lap}
        run({lap}); assert(first(lap)==1)
        -- A mirrored panel is not a screen of its own, so the external one starts at 1.
        lap.is_mirror=true; mons={lap,ext}; active=ext; wss[1].monitor=ext; ext.active_workspace=wss[1]
        M.reconcile("HDMI"); assert(first(ext)==1 and wss[1].id==1)
        lap.is_mirror=false; reset(lap); reset(ext)
        run({lap,ext},"HDMI"); assert(first(lap)==1 and first(ext)==11)
        run({ext}); assert(first(ext)==1 and ext.active_workspace.id<=10)
        reset(lap); run({lap,ext},"eDP"); assert(first(lap)==1 and first(ext)==11)
        run({lap}); assert(first(lap)==1)
        """
        subprocess.run(["lua", "-", str(self.home / "state"), str(OMARCHY)],
                       cwd=ROOT, text=True, input=script, check=True)

    def test_workspace_numbering_loads_before_omarchy_and_is_reverted(self):
        hypr, blocks = self.files["hyprland.lua"], self.m["BLOCKS"]
        self.m["write"](hypr, "require('default.hypr.omarchy')\n")
        self.old["hyprland.lua"] = hypr.read_bytes()
        self.m["write"](blocks, "1\teDP-1\tpanel\n")
        for activate, restore in [("--install", "--disable"), ("--enable", "--uninstall")]:
            self.cli(activate)
            text = hypr.read_text()
            self.assertLess(text.index("omafloat/workspaces.lua"), text.index("default.hypr.omarchy"))
            self.m["write"](blocks, "0\teDP-1\tpanel\n")
            self.cli(restore)
            self.assertEqual(blocks.read_text(), "1\teDP-1\tpanel\n")
            self.check_restored()

    @unittest.skipUnless(shutil.which("lua"), "Lua is required to test keybindings")
    def test_lua_only_super_l_changes_layout(self):
        self.m["write"](self.plugins / "zc.app-switcher/hyprland.lua", "-- stub")
        script = """
        local calls = {}
        local noop = function() end
        hl = {plugin={}, config=noop, gesture=noop, on=noop,
              unbind=function(key) calls[key] = "removed" end}
        local function capture(key, _, cmd) calls[key]=cmd end
        o = {bind=capture, rebind=capture,
             workspace_mode=function(spec) return spec.default end}
        dofile("profile/profile.lua")
        assert(calls["SUPER + L"]:find("omafloat/layout.py", 1, true))
        assert(calls["SUPER + ALT + L"] == "removed")
        assert(calls.XF86Display == "removed")
        assert(calls["SUPER + T"] == nil)
        assert(calls["SUPER + F"] == nil)
        assert(calls["SUPER + F8"] == nil)
        assert(calls["SUPER + ALT + SPACE"].panel == "io.github.andyweiboan.launchpad")
        assert(calls["SUPER + SPACE"] == nil and calls["SUPER + A"] == nil)
        assert(not pcall(o.workspace_mode, {workspace="9", mode="scrolling"}))
        assert(o.workspace_mode({default="floating"}) == "floating")
        calls = {}
        omarchy_default_bindings = false
        dofile("profile/profile.lua")
        assert(calls["SUPER + ALT + SPACE"] == nil)
        """
        subprocess.run(["lua", "-"], cwd=ROOT, text=True, input=script, check=True)

    @unittest.skipUnless(shutil.which("lua"), "Lua is required to test gestures")
    def test_lua_gestures_respect_user_owned_gestures(self):
        self.m["write"](self.plugins / "zc.app-switcher/hyprland.lua", "-- stub")
        script = """
        local noop = function() end
        local count = 0
        hl = {plugin={}, config=noop, on=noop, unbind=noop, gesture=function() count = count + 1 end}
        local keys = {}
        o = {bind=function(key) keys[key] = true end, rebind=noop, workspace_mode=noop}
        dofile("profile/profile.lua")
        assert(count == 8)
        count = 0
        omarchy_default_gestures = false
        dofile("profile/profile.lua")
        assert(count == 0)
        -- Without gestures every action still has a key.
        assert(keys["SUPER + E"] and keys["SUPER + D"] and keys["SUPER + SHIFT + E"])
        """
        subprocess.run(["lua", "-"], cwd=ROOT, text=True, input=script, check=True)

    @unittest.skipUnless(shutil.which("lua"), "Lua is required to test window decorations")
    def test_lua_decorations_and_reduced_effects(self):
        self.m["write"](self.plugins / "zc.app-switcher/hyprland.lua", "-- stub")
        self.m["write"](self.home / ".local/state/omarchy/current/theme/colors.toml",
                        'background = "#ffffff"\nforeground = "#112233"\n')
        script = """
        local noop = function() end
        local configs, rules = {}, {}
        hl = {plugin={hyprbars={}}, gesture=noop, on=noop, unbind=noop,
              config=function(c) configs[#configs+1] = c end,
              window_rule=function(r) rules[#rules+1] = r end}
        o = {bind=noop, rebind=noop, workspace_mode=noop}
        dofile("profile/profile.lua")
        assert(configs[1].plugin.hyprbars.bar_color_inactive == "rgb(ffffff)")
        assert(rules[1].match.focus == false)
        assert(rules[1]["hyprbars:title_color"] == "rgba(112233b3)")
        -- A low contrast theme gets a less faded title.
        io.open(os.getenv("HOME") .. "/.local/state/omarchy/current/theme/colors.toml", "w")
          :write('background = "#000000"\\nforeground = "#808080"\\n'):close()
        configs, rules = {}, {}
        dofile("profile/profile.lua")
        assert(rules[1]["hyprbars:title_color"] == "rgba(808080f2)", rules[1]["hyprbars:title_color"])
        for _, c in ipairs(configs) do assert(c.animations == nil) end
        io.open(os.getenv("HOME") .. "/.local/state/omafloat/reduced-effects", "w"):close()
        configs = {}
        dofile("profile/profile.lua")
        local off = false
        for _, c in ipairs(configs) do off = off or (c.animations and not c.animations.enabled) end
        assert(off)
        """
        (self.home / ".local/state/omafloat").mkdir(parents=True)
        subprocess.run(["lua", "-"], cwd=ROOT, text=True, input=script, check=True)

    @unittest.skipUnless(shutil.which("lua"), "Lua is required to test fullscreen rules")
    def test_lua_confines_only_normal_floating_windows(self):
        self.m["write"](self.plugins / "zc.app-switcher/hyprland.lua", "-- stub")
        script = """
        local noop = function() end
        local rules = {}
        hl = {plugin={confined_floats={}}, config=noop, gesture=noop, on=noop, unbind=noop,
              window_rule=function(r)
                if r["confined-floats:confine"] then rules[#rules+1] = r.match end
              end}
        o = {bind=noop, rebind=noop, workspace_mode=noop}
        dofile("profile/profile.lua")
        assert(#rules == 1 and rules[1].float == true and rules[1].fullscreen == false)
        """
        subprocess.run(["lua", "-"], cwd=ROOT, text=True, input=script, check=True)

    @unittest.skipUnless(shutil.which("lua"), "Lua is required to test snapping")
    def test_lua_snap_stays_inside_usable_area(self):
        self.m["write"](self.plugins / "zc.app-switcher/hyprland.lua", "-- stub")
        script = """
        local noop = function() end
        local binds, sent = {}, {}
        local window = {floating=true, monitor={width=2400, height=1350, scale=1.5, x=1920, y=0,
                        reserved={top=26}}}
        local function record(kind) return function(a) a.kind = kind; return a end end
        hl = {plugin={hyprbars={}}, gesture=noop, on=noop, unbind=noop, config=noop, window_rule=noop,
              get_active_window=function() return window end,
              dispatch=function(a) sent[#sent+1] = a end,
              dsp={window={resize=record("resize"), move=record("move")}}}
        o = {bind=function(key, _, f) binds[key] = f end, rebind=noop, workspace_mode=noop}
        dofile("profile/profile.lua")
        binds["SUPER + CTRL + ALT + RIGHT"]()
        -- 1600x900 logical: two columns of 785, titlebar kept below the bar.
        assert(sent[1].x == 785 and sent[1].y == 824, sent[1].x .. "x" .. sent[1].y)
        assert(sent[2].x == 1920 + 10 + 785 + 10 and sent[2].y == 66)
        assert(sent[2].x + sent[1].x + 10 == 1920 + 1600)
        sent = {}
        window.fullscreen = 2
        binds["SUPER + CTRL + ALT + UP"]()
        assert(#sent == 0)
        window.fullscreen = 0
        window.floating = false
        binds["SUPER + CTRL + ALT + LEFT"]()
        assert(#sent == 0)
        """
        subprocess.run(["lua", "-"], cwd=ROOT, text=True, input=script, check=True)

    def test_disable_and_enable_without_rebuilding(self):
        with self.assertRaisesRegex(RuntimeError, "install"):
            self.cli("--enable")
        self.cli("--install")
        self.m["write"](self.files["spotlight.json"], {"mine": True})
        self.cli("--disable")
        self.cli("--disable")
        self.check_restored()
        self.assertFalse(self.files["spotlight.json"].exists())
        self.cli("--enable")
        self.cli("--enable")
        self.m["prepare"].assert_called_once()
        self.assertEqual((self.plugins / "odock/local").read_text(), "new")
        self.assertEqual(self.m["read"](self.files["spotlight.json"]), {"mine": True})
        self.assertFalse(self.m["DISABLED"].exists())
        self.cli("--uninstall")
        self.check_restored()

    def test_failed_enable_restores_and_can_retry(self):
        self.cli("--install")
        self.cli("--disable")
        self.loader.side_effect = RuntimeError("abi")
        with self.assertRaisesRegex(RuntimeError, "abi"):
            self.cli("--enable")
        self.check_restored()
        self.loader.side_effect = None
        self.cli("--enable")
        self.cli("--disable")
        self.cli("--uninstall")
        self.assertFalse(self.m["DISABLED"].exists())
        self.check_restored()

    def test_install_all_selects_every_optional(self):
        tools = self.m["integrations"]
        with patch.object(tools, "local", return_value="/usr/bin/example"), \
                patch.object(tools, "services"), patch.dict(self.m, offer_reboot=Mock()):
            self.cli("--install-all")
            self.m["offer_reboot"].assert_called_once_with()
        groups, = self.m["install_packages"].call_args.args
        self.assertEqual(groups, {"core", *tools.catalog()})
        backup, = self.m["STORE"].glob("backup-*")
        self.assertEqual(set(self.m["read"](backup / "inventory.json")["integrations"]),
                         set(tools.catalog()))

    def test_reinstall_all_restores_then_installs_without_reboot(self):
        self.cli("--install")
        old = self.m["read"](self.m["ACTIVE"])["folder"]
        tools = self.m["integrations"]
        with patch.object(tools, "local", return_value="/usr/bin/example"), \
                patch.object(tools, "services"), patch.dict(self.m, offer_reboot=Mock()):
            self.cli("--reinstall-all")
            self.m["offer_reboot"].assert_not_called()
            new = self.m["read"](self.m["ACTIVE"])["folder"]
            self.assertNotEqual(old, new)
            self.assertTrue((self.m["STORE"] / old / "after/profile").is_dir())
            self.assertFalse(self.m["DISABLED"].exists())
            self.m["install_packages"].assert_called_with({"core", *tools.catalog()})
            self.cli("--uninstall")
            self.check_restored()

    def test_reinstall_failure_keeps_previous_build(self):
        self.cli("--install")
        with patch.dict(self.m, install=Mock(side_effect=RuntimeError("build failed")), offer_reboot=Mock()):
            with self.assertRaisesRegex(RuntimeError, "build failed"):
                self.cli("--reinstall-all")
            self.m["offer_reboot"].assert_not_called()
        self.check_restored()
        self.cli("--enable")
        self.assertTrue(self.m["ACTIVE"].exists())

    def test_reinstall_without_active_profile_and_saved_protocols(self):
        with patch.dict(self.m, install=Mock(), offer_reboot=Mock()):
            self.cli("--reinstall-all")
            self.m["install"].assert_called_once_with(list(self.m["integrations"].catalog()), [])
            self.m["write"](self.m["DISABLED"], {"folder": "previous"})
            self.m["write"](self.m["STORE"] / "previous/inventory.json", {"protocols": ["game=123"]})
            self.cli("--reinstall-all")
            self.assertEqual(self.m["install"].call_args.args[1], ["game=123"])
            self.cli("--reinstall-all", "--heroic-protocol", "game=456")
            self.assertEqual(self.m["install"].call_args.args[1], ["game=456"])
            self.m["offer_reboot"].assert_not_called()

    def test_reboot_only_after_confirmed_profile_change(self):
        with patch("sys.stdin", isatty=Mock(return_value=True)), \
                patch.object(sys.stdout, "isatty", return_value=True), \
                patch("builtins.input", side_effect=["Y", "yes"]) as prompt:
            self.cli("--install")
            self.m["run"].assert_called_with("omarchy", "system", "reboot")
            self.cli("--install")
            self.cli("--disable")
            self.cli("--enable")
            self.assertEqual(prompt.call_count, 1)
            self.cli("--uninstall")
            self.m["run"].assert_called_with("omarchy", "system", "reboot")
            self.cli("--uninstall")
            self.assertEqual(prompt.call_count, 2)
        self.check_restored()

    def test_reboot_can_be_deferred(self):
        with patch("sys.stdin", isatty=Mock(return_value=True)), \
                patch.object(sys.stdout, "isatty", return_value=True), \
                patch("builtins.input", side_effect=["", "n", EOFError, KeyboardInterrupt]):
            for _ in range(4):
                self.m["offer_reboot"]()
        with patch("sys.stdin", io.StringIO("yes\n")), patch.object(sys.stdout, "isatty", return_value=True):
            self.m["offer_reboot"]()
        self.m["run"].assert_not_called()

    def test_no_reboot_after_rollback(self):
        self.loader.side_effect = RuntimeError("invalid module")
        with patch.dict(self.m, offer_reboot=Mock()):
            with self.assertRaisesRegex(RuntimeError, "invalid module"):
                self.cli("--install")
            self.m["offer_reboot"].assert_not_called()
        self.check_restored()

    def test_packages_are_installed_with_pkexec(self):
        self.m["STORE"].mkdir(parents=True)
        missing = lambda args, **_: Mock(returncode=127, stdout=args[-1] + "\n", stderr="")
        with patch("subprocess.run", side_effect=missing), patch("shutil.which", return_value=None):
            self.packages({"core", "pipeasio"})
        repo, aur = [c.args for c in self.m["run"].call_args_list]
        self.assertEqual(repo[:2], ("pkexec", "/usr/bin/omarchy-pkg-add"))
        self.assertEqual(aur[0], "yay")
        self.assertEqual(aur[aur.index("--sudo") + 1], "pkexec")
        self.assertEqual(aur[-1], "pipeasio")
        self.assertNotIn("sudo", repo + aur)

    def with_launchpad(self):
        def prepare(*args):
            return self.prepare(*args) + [{"id": self.m["LAUNCHPAD"], "kinds": ["overlay"]}]
        self.m["prepare"].side_effect = prepare
        return self.m["MENU"]

    def test_apps_menu_tracks_active_profile(self):
        path = self.with_launchpad()
        original = '{\n  // keep this\n  "items": {"apps": {"action": "custom"}, "notes": {"label": "Notes"},},\n}\n'
        self.m["write"](path, original)
        for activate, restore in [("--install", "--disable"), ("--enable", "--uninstall")]:
            self.cli(activate)
            items = self.m["read"](path)["items"]
            self.assertEqual(items["apps"]["action"], "omarchy-shell shell summon io.github.andyweiboan.launchpad")
            self.assertEqual(items["apps"]["provider"], "apps")
            self.assertEqual(items["notes"]["label"], "Notes")
            self.cli(restore)
            self.assertEqual(path.read_text(), original)

    def test_apps_menu_keeps_later_changes(self):
        path = self.with_launchpad()
        self.cli("--install")
        self.m["write"](path, {**self.m["read"](path), "notes": {"label": "Notes"}})
        self.cli("--disable")
        self.assertEqual(self.m["read"](path), {"notes": {"label": "Notes"}})
        self.cli("--enable")
        self.m["write"](path, {"apps": {"action": "my-launcher"}})
        self.cli("--uninstall")
        self.assertEqual(self.m["read"](path)["apps"]["action"], "my-launcher")

    def test_apps_menu_rollback_removes_new_extension(self):
        path = self.with_launchpad()
        self.m["wait_shell"].side_effect = [None, RuntimeError("validation"), None, None]
        with self.assertRaisesRegex(RuntimeError, "validation"):
            self.cli("--install")
        self.assertFalse(path.exists())
        self.check_restored()

    def hide_bar(self):
        flag = self.m["BAR_OFF"]
        self.m["write"](flag, "original")

        def toggle(*cmd, **kwargs):
            if cmd == ("omarchy", "toggle", "bar", "off"):
                flag.unlink()

        self.m["run"].side_effect = toggle
        return flag

    def test_hidden_bar_is_shown_before_validation_and_restored(self):
        flag = self.hide_bar()
        with patch.dict(self.m, missing_packages=lambda groups: {}):
            self.cli("--dry-run")
        self.assertTrue(flag.exists())

        def check_bar(expected, forbidden, **kwargs):
            if "test.widget" in expected:
                self.assertFalse(flag.exists())

        self.m["wait_shell"].side_effect = check_bar
        for activate, restore in [("--install", "--disable"), ("--enable", "--uninstall")]:
            self.cli(activate)
            self.assertFalse(flag.exists())
            self.cli(restore)
            self.assertEqual(flag.read_text(), "original")
            self.m["run"].assert_any_call("omarchy-shell", "-q", "omarchy.bar", "syncHidden")
            self.check_restored()

    def test_hidden_bar_is_restored_after_shell_failure(self):
        flag = self.hide_bar()
        self.m["wait_shell"].side_effect = [None, RuntimeError("validation"), None, None]
        with self.assertRaisesRegex(RuntimeError, "validation"):
            self.cli("--install")
        self.m["run"].assert_any_call("omarchy", "toggle", "bar", "off")
        self.assertEqual(flag.read_text(), "original")
        self.check_restored()

    def test_bar_toggle_failure_rolls_back(self):
        self.m["write"](self.m["BAR_OFF"], "")
        with self.assertRaisesRegex(RuntimeError, "show the top bar"):
            self.cli("--install")
        self.check_restored()

    def test_later_bar_choice_is_kept(self):
        self.cli("--install")
        flag = self.m["BAR_OFF"]
        self.m["write"](flag, "hidden later")
        self.cli("--uninstall")
        self.assertEqual(flag.read_text(), "hidden later")

    def test_later_monitor_choice_is_kept(self):
        monitors = self.m["MONITORS"]
        monitors.write_text("original")
        self.cli("--install")
        monitors.write_text("chosen later")
        self.cli("--uninstall")
        self.assertEqual(monitors.read_text(), "chosen later")
        saved, = self.m["STORE"].glob("backup-*/before/monitors.lua")
        self.assertEqual(saved.read_text(), "original")
        self.check_restored()

    def test_effects_switch_needs_profile(self):
        with self.assertRaisesRegex(RuntimeError, "Install and enable"):
            self.cli("--effects", "reduced")
        self.cli("--install")
        marker = self.m["STORE"] / "reduced-effects"
        self.cli("--effects", "reduced")
        self.assertTrue(marker.exists())
        self.cli("--effects", "full")
        self.assertFalse(marker.exists())
        self.assertEqual(self.native.effects_mode(self.m["STORE"]), "full")
        self.cli("--effects", "standard")
        self.assertEqual(self.native.effects_mode(self.m["STORE"]), "standard")

    def test_island_reserves_center_and_keeps_calendar_in_drawer(self):
        base = {"bar": {"centerAnchor": "omarchy.clock", "layout": {
            "left": [{"id": "omarchy.media"}, {"id": "old.spaces"}],
            "centerBegin": [{"id": "omarchy.indicators"}],
            "center": [{"id": "omarchy.clock"}, {"id": "omarchy.keyboard-layout"}],
            "centerEnd": [{"id": "omarchy.weather"}],
            "right": [{"id": "omarchy.power", "showPercentage": False}],
            "tray": [{"id": "omarchy.monitor"}]}},
            "disabledPlugins": ["omarchy.workspaces", "omarchy.tray"]}
        manifests = [{"id": self.m["ISLAND"], "kinds": ["service"]}]
        for name in (self.m["SPACES"], self.m["TOP_MENU"], "tmn73.calendar", self.m["WIDGETS"], "test.player"):
            manifests.append({"id": name, "kinds": ["bar-widget"],
                              "barWidget": {"defaultSection": "centerEnd"}})
        cfg = self.m["configure"](base, manifests)
        self.assertEqual(self.m["configure"](cfg, manifests), cfg)
        self.assertIn("centerAnchor", base["bar"])
        self.assertNotIn("centerAnchor", cfg["bar"])
        sections = cfg["bar"]["layout"]
        for section in ("centerBegin", "center", "centerEnd"):
            self.assertEqual(sections[section], [])
        self.assertEqual([e["id"] for e in sections["left"]], [self.m["TOP_MENU"]])
        self.assertEqual([e["id"] for e in sections["right"]],
                         [self.m["SPACES"], "omarchy.tray", "omarchy.indicators", "omarchy.power", self.m["WIDGETS"]])
        self.assertFalse(sections["right"][3]["showPercentage"])
        self.assertNotIn("omarchy.tray", cfg["disabledPlugins"])
        self.assertIn("omarchy.workspaces", cfg["disabledPlugins"])
        drawer = {e["id"]: e for e in sections["tray"]}
        self.assertEqual(set(drawer), {"omarchy.keyboard-layout", "omarchy.weather", "omarchy.monitor",
                                       "tmn73.calendar", "test.player"})
        self.assertEqual(drawer["tmn73.calendar"]["format"], "dd")
        widgets = sections["right"][-1]
        self.assertFalse(widgets["compact"])
        self.assertTrue(widgets["grid"])
        self.assertEqual(widgets["cards"], ["clock"])
        self.assertFalse(widgets["clockSeconds"])
        self.assertEqual(widgets["timeFormat"], "24h")
        self.assertNotIn("clockZones", widgets)
        self.assertEqual(cfg["bar"]["background"], "opaque")
        self.assertEqual(widgets["columns"], 2)
        self.assertLessEqual(4 * widgets["tileSize"] + 3 * 10 + 2 * 20 + 35 + 100, 720)

    def test_agents_stays_on_bar_with_its_settings_and_returns_to_tray_on_disable(self):
        shell = self.files["shell.json"]
        base = self.m["read"](shell)
        agents = {"id": "omarchy.agents", "refreshIntervalSec": 600}
        bluetooth = {"id": "omarchy.bluetooth"}
        base["bar"]["layout"].update(tray=[agents], right=[bluetooth])
        self.m["write"](shell, base)
        self.old["shell.json"] = shell.read_bytes()
        self.m["prepare"].side_effect = lambda *args: self.prepare(*args) + [
            {"id": self.m["ISLAND"], "kinds": ["service"]}]

        for action in ("--install", "--enable"):
            self.cli(action)
            cfg = self.m["read"](shell)
            layout = cfg["bar"]["layout"]
            self.assertEqual(layout["right"], [{"id": "omarchy.tray"}, agents, bluetooth])
            self.assertNotIn("omarchy.agents", cfg["disabledPlugins"])
            self.assertEqual(sum(item["id"] == "omarchy.agents"
                                 for section in layout.values() for item in section), 1)
            self.cli("--disable")
            self.check_restored()

    def test_widget_and_spaces_preferences_survive_reactivation(self):
        spaces, widgets = self.m["SPACES"], self.m["WIDGETS"]
        self.native.ctl.return_value = "[]"
        self.m["prepare"].side_effect = lambda *a: self.prepare(*a) + [
            {"id": name, "kinds": ["bar-widget"]} for name in (spaces, widgets)]
        shell = self.files["shell.json"]
        self.cli("--install")
        cfg = self.m["read"](shell)
        bar = {e["id"]: e for e in cfg["bar"]["layout"]["right"]}
        bar[spaces].update(iconSize=18, previewActive=False)
        bar[widgets].update(cards=["clock", "media"], clockZones=["UTC"], spacing=8)
        self.m["write"](shell, cfg)
        self.cli("--disable")
        self.check_restored()
        self.cli("--enable")
        restored = self.m["read"](shell)["bar"]["layout"]["right"]
        self.assertEqual({e["id"]: e for e in restored}, bar)
        self.cli("--uninstall")
        self.check_restored()

    def test_widgets_fit_shortest_logical_screen_on_activation(self):
        monitors = [{"height": 900, "width": 1600, "scale": 1},
                    {"height": 1600, "width": 900, "scale": 1.5, "transform": 1}]
        self.native.ctl.side_effect = lambda *args: json.dumps(monitors) if args == ("-j", "monitors") else "[]"
        self.m["prepare"].side_effect = lambda *a: self.prepare(*a) + [
            {"id": self.m["WIDGETS"], "kinds": ["bar-widget"]}]
        self.cli("--install")
        def grid():
            right = self.m["read"](self.files["shell.json"])["bar"]["layout"]["right"]
            return next(e for e in right if e["id"] == self.m["WIDGETS"])
        self.assertEqual(grid()["columns"], 2)
        self.assertLessEqual(4 * grid()["tileSize"] + 3 * grid()["spacing"], 450)
        self.cli("--disable")
        monitors[1]["scale"] = 2
        self.cli("--enable")
        self.assertEqual(grid()["columns"], 3)
        self.assertLessEqual(3 * grid()["tileSize"] + 2 * grid()["spacing"], 450 * 0.75)

    def test_spaces_replaces_native_widget_and_launchpad_stays_in_dock(self):
        spaces, launchpad = self.m["SPACES"], self.m["LAUNCHPAD"]
        shell = self.files["shell.json"]
        base = self.m["read"](shell)
        base["bar"]["layout"]["left"].append({"id": "omarchy.workspaces"})
        self.m["write"](shell, base)
        self.old["shell.json"] = shell.read_bytes()
        self.inventory["active"].append("omarchy.workspaces")
        manifests = [{"id": "odock", "kinds": ["panel"]},
                     {"id": spaces, "kinds": ["bar-widget"], "barWidget": {"defaultSection": "left"}},
                     {"id": launchpad, "kinds": ["overlay"]},
                     {"id": self.m["ISLAND"], "kinds": ["service"]}]
        def prepare(*args):
            self.prepare(*args)
            return manifests

        self.m["prepare"].side_effect = prepare
        self.cli("--install")
        cfg = self.m["read"](self.files["shell.json"])
        ids = [item["id"] for item in cfg["plugins"]]
        self.assertNotIn(spaces, ids)
        self.assertEqual(ids.count(launchpad), 1)
        bar = [item["id"] for section in cfg["bar"]["layout"].values() for item in section]
        self.assertEqual(bar.count(spaces), 1)
        indicator = cfg["bar"]["layout"]["right"][0]
        self.assertEqual(indicator["id"], spaces)
        self.assertTrue(indicator["perMonitor"])
        self.assertTrue(indicator["previewActive"])
        self.assertEqual(indicator["previewStyle"], "windows")
        self.assertEqual(indicator["showApps"], "hover")
        self.assertTrue(self.m["wait_shell"].call_args.kwargs["verify_spaces"])
        self.assertNotIn("omarchy.workspaces", bar)
        self.assertIn("omarchy.workspaces", cfg["disabledPlugins"])
        dock = next(item for item in cfg["plugins"] if item["id"] == "odock")
        apps, pinned = dock["items"]
        self.assertEqual(apps["label"], "Apps")
        self.assertEqual(apps["exec"], f"omarchy-shell shell toggle {launchpad}")
        self.assertEqual(pinned, {"desktop": "firefox"})
        self.assertEqual(self.m["configure"](cfg, manifests), cfg)
        expected, forbidden = self.m["wait_shell"].call_args.args
        self.assertTrue({spaces, launchpad} <= expected)
        self.assertTrue({spaces, launchpad}.isdisjoint(forbidden))
        self.assertIn("omarchy.workspaces", forbidden)
        self.assertNotIn("omarchy.workspaces", expected)
        self.cli("--uninstall")
        self.check_restored()

        cfg = self.m["configure"]({"dock": {"visibility": "off"}}, manifests)
        self.assertEqual({p["id"] for p in cfg["plugins"]}, {launchpad, self.m["ISLAND"]})
        self.assertEqual(cfg["bar"]["layout"]["right"][0]["id"], spaces)

    def test_spaces_without_island_replaces_native_widget_in_any_section(self):
        spaces = self.m["SPACES"]
        saved = {"id": spaces, "previewStyle": "windows", "previewActive": True}
        base = {"bar": {"layout": {"left": [{"id": "omarchy.menu"}, saved],
                                   "right": [{"id": "omarchy.workspaces"}]}},
                "disabledPlugins": [spaces]}
        manifests = [{"id": spaces, "kinds": ["bar-widget"], "barWidget": {"defaultSection": "left"}}]
        cfg = self.m["configure"](base, manifests)
        layout = cfg["bar"]["layout"]
        self.assertEqual([item["id"] for item in layout["left"]], ["omarchy.menu"])
        self.assertEqual(layout["right"], [saved])
        self.assertNotIn(spaces, cfg["disabledPlugins"])
        self.assertEqual(self.m["configure"](cfg, manifests), cfg)

    def test_dock_orders_installed_pins_and_resolves_package_ids(self):
        expected = ["browser", "folio", "omarchy-terminal", "omarchy-agent-codex",
                    "AppFlowy", "Notion", "md.obsidian.Obsidian", "app.inkdrop.Inkdrop",
                    "org.gnome.Geary", "io.element.Element", "discord", "extra-z", "extra-a"]
        apps = {name: [] for name in expected}
        apps["browser"] = ["Network", "WebBrowser"]
        apps["chromium"] = ["WebBrowser"]
        self.m["dock_apps"] = lambda: apps
        pins = ["extra-z", "com.discord.libdiscord", "missing", None, "extra-a",
                "obsidian.desktop", *reversed(expected[:10]), "firefox", "discord.desktop"]
        cfg = self.m["configure"]({"dock": {"pinned": pins}}, [{"id": "odock", "kinds": ["panel"]}])
        self.assertEqual(cfg["plugins"][0]["items"], [{"desktop": app} for app in expected])
        self.assertEqual(cfg["dock"]["pinned"], pins)
        self.assertEqual(self.m["dock_pins"](["missing", "firefox", 1]), [])
        self.assertEqual(self.m["dock_pins"](["com.discord.libdiscord"]), ["discord"])

    def test_dock_visibility_and_edge(self):
        manifests = [{"id": "odock", "kinds": ["panel"]}]
        for visibility, empty in (("always", True), ("first-app", True), ("hidden", False)):
            dock = {"visibility": visibility, "position": "left", "pinned": []}
            cfg = self.m["configure"]({"dock": dock}, manifests)
            self.assertEqual(cfg["plugins"], [{"id": "odock", "edge": "left", "items": [],
                                               "autohide": True, "dodge": False,
                                               "showWhenEmpty": empty}])
        self.m["write"](self.files["shell.json"], {"dock": {"visibility": "off"}})
        self.cli("--install")
        cfg = self.m["read"](self.files["shell.json"])
        self.assertEqual(cfg["dock"]["visibility"], "off")
        self.assertNotIn("odock", [p["id"] for p in cfg["plugins"]])
        expected, forbidden = self.m["wait_shell"].call_args.args
        self.assertNotIn("odock", expected)
        self.assertIn("odock", forbidden)

    def test_island_effects_reversible_and_reload_failure(self):
        path = self.files["dynamic-island.json"]
        self.m["write"](path, {"glass": True, "locale": "pt_BR"})
        old = path.read_bytes()
        self.m["prepare"].side_effect = lambda *a: self.prepare(*a) + [
            {"id": self.m["ISLAND"], "kinds": ["service"]}]
        self.cli("--install")
        self.assertEqual(self.m["read"](path), {"glass": False, "locale": "pt_BR"})
        self.cli("--effects", "full")
        self.assertTrue(self.m["read"](path)["glass"])
        with patch.object(self.native, "set_glass") as switch, \
                patch.dict(self.m, validate_hypr=Mock(side_effect=RuntimeError("reload failed"))):
            with self.assertRaisesRegex(RuntimeError, "reload failed"):
                self.cli("--effects", "reduced")
            self.assertEqual([c.args[1] for c in switch.call_args_list], [False, True])
        self.assertTrue(self.m["read"](path)["glass"])
        self.assertEqual(self.native.effects_mode(self.m["STORE"]), "full")
        self.cli("--effects", "reduced")
        self.assertFalse(self.m["read"](path)["glass"])
        self.cli("--uninstall")
        self.assertEqual(path.read_bytes(), old)

    def test_hyprglass_is_opt_in_at_login_and_runtime(self):
        native = runpy.run_path(str(ROOT / "profile/native.py"))["load"].__globals__
        self.m["write"](self.home / "abi.json", {"abi": "current", "modules": ["hymission", "hyprglass"]})
        loaded = {}
        def ctl(_, action, path):
            name = Path(path).stem
            if action == "load":
                self.assertNotIn(name, loaded)
                loaded[name] = {"name": name}
            else:
                self.assertEqual(action, "unload")
                del loaded[name]
        native.update(ctl=ctl, version=lambda: {"abiHash": "current"}, modules=lambda: loaded)
        native["load"](self.home)
        self.assertEqual(set(loaded), {"hymission"})
        native["set_glass"](self.home, True)
        self.assertEqual(set(loaded), {"hymission", "hyprglass"})
        native["set_glass"](self.home, False)
        self.assertEqual(set(loaded), {"hymission"})
        loaded.clear()
        self.m["write"](self.m["STORE"] / "full-effects", "")
        native["load"](self.home)
        self.assertEqual(set(loaded), {"hymission", "hyprglass"})
        loaded.clear()
        self.m["write"](self.m["STORE"] / "reduced-effects", "")
        native["load"](self.home)
        self.assertEqual(set(loaded), {"hymission"})

    def test_layout_failed_reload_loses_nothing(self):
        self.cli("--install")
        layout = self.m["layout"]
        default = self.m["LAYOUT"]
        override = default.parent / "2.lua"
        override.write_text("later")
        with patch.object(layout, "ctl", side_effect=["ok", '["invalid config"]', "ok"]):
            with self.assertRaisesRegex(RuntimeError, "invalid config"):
                layout.toggle(self.m["STATE"])
        self.assertEqual(default.read_text(), layout.FLOATING)
        self.assertEqual(override.read_text(), "later")

    def test_layout_chosen_in_omarchy_menu(self):
        self.cli("--install")
        layout = self.m["layout"]
        default = self.m["LAYOUT"]
        default.write_text(layout.SCROLLING)
        with patch.object(layout, "ctl", return_value='[""]'):
            self.assertEqual(layout.toggle(self.m["STATE"]), "Floating")
        self.assertEqual(default.read_text(), layout.FLOATING)

    def test_layout_rollback_after_activation_failure(self):
        override = self.m["LAYOUT"].parent / "9.lua"
        override.write_text("previous")
        self.loader.side_effect = RuntimeError("failed")
        with self.assertRaisesRegex(RuntimeError, "failed"):
            self.cli("--install")
        self.assertEqual(override.read_text(), "previous")
        self.check_restored()

    def test_layout_link_is_never_followed(self):
        link = self.m["LAYOUT"].parent / "9.lua"
        link.symlink_to(self.m["LAYOUT"])
        with self.assertRaisesRegex(RuntimeError, "Cannot manage layout"):
            self.cli("--install")
        self.assertTrue(link.is_symlink())
        self.check_restored()

    def test_optionals(self):
        tools = self.m["integrations"]
        self.assertEqual(len(tools.catalog()), 10)
        with patch.object(tools, "local", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Install yabridge separately"):
                self.cli("--install", "--with", "yabridge")
            with self.assertRaisesRegex(ValueError, "Unknown integration"):
                self.cli("--install", "--with", "bad")
        self.m["prepare"].assert_not_called()
        self.check_restored()

    def test_optional_registration_and_uninstall(self):
        tools = self.m["integrations"]
        self.m["write"](self.home / ".config/heroic/GamesConfig/123.json", {})
        with patch.object(tools, "local", return_value="/usr/bin/heroic-url-handler"):
            self.cli("--install", "--heroic-protocol", "example=123")
            self.cli("--install", "--heroic-protocol", "example=123")
            self.m["prepare"].assert_called_once()
        desktop = self.m["DATA"] / "applications/omafloat-heroic-example.desktop"
        self.assertIn('Exec="/usr/bin/heroic-url-handler" 123 %u', desktop.read_text())
        self.cli("--uninstall")
        self.assertFalse(desktop.exists())
        self.check_restored()

    def test_optional_registration_collision(self):
        tools = self.m["integrations"]
        self.m["write"](self.home / ".config/heroic/GamesConfig/123.json", {})
        desktop = self.m["DATA"] / "applications/omafloat-heroic-example.desktop"
        self.m["write"](desktop, "mine")
        with patch.object(tools, "local", return_value="/bin/heroic-url-handler"):
            with self.assertRaisesRegex(RuntimeError, "already exists"):
                self.cli("--install", "--heroic-protocol", "example=123")
        self.assertEqual(desktop.read_text(), "mine")
        self.check_restored()

    def test_per_app_commands(self):
        tools = self.m["integrations"]
        root = self.m["PROFILE"]
        self.m["write"](root / "tools.json", dict.fromkeys(tools.catalog()))
        with patch.object(os, "execvpe") as launch:
            tools.execute(root, "ripdrag", [])
            self.assertIn("--keep", launch.call_args.args[1])
            tools.execute(root, "ripdrag", ["--my file"])
            self.assertEqual(launch.call_args.args[1][1:], ["-x", "--", "--my file"])
            tools.execute(root, "gtk-nocsd", ["editor", "two words"])
            self.assertEqual(launch.call_args.args[1], ["editor", "two words"])
            self.assertIn("libgtk-nocsd.so.0", launch.call_args.args[2]["LD_PRELOAD"])
            tools.execute(root, "wnfp", ["wine", "app.exe"])
            self.assertEqual(launch.call_args.args[1][1:], ["wine", "app.exe"])
            with self.assertRaisesRegex(ValueError, "Wine prefix"):
                tools.execute(root, "pipeasio", ["register", str(self.home)])
            (self.home / "system.reg").touch()
            tools.execute(root, "pipeasio", ["register", str(self.home)])
            self.assertEqual(launch.call_args.args[2]["WINEPREFIX"], str(self.home))
            tools.execute(root, "yabridge", [])
            self.assertEqual(launch.call_args.args[1][-1], "status")

    def test_desktop_services_opt_in(self):
        tools = self.m["integrations"]
        root = self.m["PROFILE"]
        with patch.object(tools.subprocess, "run") as run:
            tools.services(root, True)
            run.assert_not_called()
            self.m["write"](root / "tools.json", {"xembsni": "/bin/xembsni"})
            self.m["write"](root / "service-id", "example")
            run.return_value.returncode = 0
            tools.services(root, True)
            self.assertEqual(run.call_count, 1)
            run.return_value.returncode = 1
            tools.services(root, True)
            self.assertEqual(run.call_args.args[0][0], "systemd-run")
            tools.services(root, False)
            self.assertIn("stop", run.call_args.args[0])

    def check_restored(self):
        self.assertFalse(self.m["ACTIVE"].exists())
        self.assertFalse(self.m["PROFILE"].exists())
        self.assertEqual(self.old, {k: p.read_bytes() for k, p in self.files.items() if p.exists()})
        self.assertEqual((self.plugins / "odock/local").read_text(), "old version, dirty")

    def test_install_uninstall(self):
        self.cli("--install")
        self.m["run"].assert_any_call(self.plugins / "xuanping.trackpad/bin/trackpad-pack",
                                     "apply", stdout=subprocess.DEVNULL)
        self.assertEqual(self.m["read"](self.files["features.json"]),
                         {"swipe4": False, "drag3fg": True, "macosAccel": False, "scrollFactor": 0.3})
        self.cli("--install")
        self.m["prepare"].assert_called_once()
        cfg = self.m["read"](self.files["shell.json"])
        self.assertEqual(cfg["plugins"], [{"id": "odock", "items": [{"desktop": "firefox"}],
                                           "edge": "bottom", "autohide": True, "dodge": False,
                                           "showWhenEmpty": True}])
        self.assertEqual(cfg["bar"]["layout"]["left"], [{"id": "omarchy.clock"}])
        self.assertEqual(cfg["bar"]["layout"]["right"], [{"id": "test.widget"}])
        self.assertEqual(set(cfg["disabledPlugins"]), {"omarchy.background", "omarchy.notifications",
                                                       "omarchy.dock", "omarchy.audio", "omarchy.workspaces"})
        self.assertIn("floating", self.files["default.lua"].read_text())
        backup, = self.m["STORE"].glob("backup-*")
        self.assertEqual(self.m["read"](backup / "inventory.json")["active"], ["old.service"])
        self.files["bindings.lua"].write_text("later")
        (self.plugins / "odock/local").write_text("later plugin")
        self.cli("--uninstall")
        self.cli("--uninstall")
        self.check_restored()
        self.assertEqual((backup / "after/bindings.lua").read_text(), "later")
        self.assertEqual((backup / "after/plugins/odock/local").read_text(), "later plugin")

    def test_failed_build_does_not_change_session(self):
        self.m["prepare"].side_effect = RuntimeError("build")
        with self.assertRaisesRegex(RuntimeError, "build"):
            self.cli("--install")
        self.m["wait_shell"].assert_not_called()
        self.check_restored()

    def test_retry_builds_only_unfinished_or_invalid_components(self):
        rows = [("make", "example", "owner/example", "a" * 40),
                ("go", "monitor", "owner/monitor", "b" * 40)]
        builds = []

        def build(command, *args, cwd=None, stdout=None):
            if command == "make":
                builds.append(command)
                (cwd / "example.so").write_bytes(b"module")
            if command == "go":
                builds.append(command)
                args[-2].write_bytes(b"monitor")
                if len(builds) == 2:
                    raise RuntimeError("interrupted")

        self.m.update(prepare=self.prepare_builds, sources=lambda: rows, integrate=Mock(),
                      checkout=lambda src, *_: src.mkdir(), run=build)
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.cli("--install")
        self.check_restored()
        self.cli("--install")
        self.assertEqual(builds, ["make", "go", "go"])
        self.assertEqual(self.m["read"](self.m["PROFILE"] / "abi.json")["modules"], ["example"])
        (self.m["PROFILE"] / "example.so").write_bytes(b"user edit")
        self.cli("--uninstall")
        self.inventory["hyprland"]["abiHash"] = "changed"
        self.cli("--install")
        self.assertEqual(builds[-1], "make")
        self.cli("--uninstall")
        (self.m["STORE"] / "build-cache/monitor/monitor").write_bytes(b"damaged")
        self.cli("--install")
        self.assertEqual(builds, ["make", "go", "go", "make", "go"])
        self.cli("--uninstall")
        rows[0] = (*rows[0][:-1], "c" * 40)
        self.cli("--install")
        self.assertEqual(builds, ["make", "go", "go", "make", "go", "make"])

    def test_rollback_reuses_cargo_binary_and_refreshes_session_files(self):
        tools = self.m["integrations"]
        self.m["checkout"] = Mock()
        self.loader.side_effect = [RuntimeError("activation failed"), None]
        builds = []

        def cargo(cmd, **kwargs):
            builds.append(cmd[0])
            target = cmd[cmd.index("--target-dir") + 1] / "release" / cmd[-1]
            self.m["write"](target, "compiled")
            target.chmod(0o700)

        with patch.object(tools, "local", return_value=None), patch.object(tools, "services"), \
                patch("subprocess.run", side_effect=cargo):
            with self.assertRaisesRegex(RuntimeError, "activation failed"):
                self.cli("--install", "--with", "xembsni")
            self.check_restored()
            previous, = self.m["STORE"].glob("backup-*/after/profile")
            (previous / "bin/xembsni").write_text("edited")
            self.cli("--install", "--with", "xembsni")
        self.assertEqual(builds, ["cargo"])
        self.m["checkout"].assert_called_once()
        profile = self.m["PROFILE"]
        self.assertEqual((profile / "bin/xembsni").read_text(), "compiled")
        self.assertNotEqual((profile / "service-id").read_text(), (previous / "service-id").read_text())

    def test_legacy_backup_seeds_cache_only_with_matching_build(self):
        backup = self.m["STORE"] / "backup-old"
        old = backup / "after/profile"
        write = self.m["write"]
        write(old / "abi.json", {"abi": "test", "modules": ["hymission"]})
        write(old / "hymission.so", "old module")
        write(old / "hymission-search-input", "helper")
        (old / "hymission-search-input").chmod(0o700)
        write(old / "bin/dethumb", "optional")
        (old / "bin/dethumb").chmod(0o700)
        write(backup / "inventory.json", dict(self.inventory, integrations={"dethumb": None}))
        write(backup / "plugins.lock", "changed")
        write(backup / "integrations.lock", ROOT / "profile/integrations.lock")
        self.m.update(prepare=self.prepare_builds, integrate=Mock(), checkout=Mock(side_effect=AssertionError))
        rows = [row for row in self.m["sources"]() if row[1] == "hymission"]
        stage = self.home / "stage"
        profile = stage / "profile"
        cache = self.m["BuildCache"](self.m["STORE"], profile, "test", ROOT)
        self.assertFalse(list(cache.legacy_profiles("hymission", False)))
        write(backup / "plugins.lock", ROOT / "plugins.lock")
        self.m["prepare"](stage, rows, cache)
        self.m["integrations"].prepare({"dethumb": None}, stage, self.m["checkout"], cache)
        self.assertEqual((profile / "hymission-search-input").read_text(), "helper")
        self.assertEqual((profile / "bin/dethumb").read_text(), "optional")
        self.assertTrue((cache.root / "hymission/manifest.json").is_file())
        self.assertTrue((cache.root / "dethumb/manifest.json").is_file())
        self.m["checkout"].assert_not_called()
        (cache.root / "hymission/hymission-search-input").unlink()
        other = self.home / "retry"
        cache = self.m["BuildCache"](self.m["STORE"], other / "profile", "test", ROOT)
        self.m["checkout"].side_effect = RuntimeError("missing helper")
        with self.assertRaisesRegex(RuntimeError, "missing helper"):
            self.m["prepare"](other, rows, cache)
        self.assertFalse((other / "profile/hymission.so").exists())

    def test_failure_before_switch(self):
        self.m["wait_shell"].side_effect = [RuntimeError("disable"), None, None]
        with self.assertRaisesRegex(RuntimeError, "disable"):
            self.cli("--install")
        self.check_restored()

    def test_mid_install_rollback(self):
        self.loader.side_effect = RuntimeError("invalid module")
        with self.assertRaisesRegex(RuntimeError, "invalid module"):
            self.cli("--install")
        self.check_restored()

    def test_failed_validation(self):
        self.m["wait_shell"].side_effect = [None, RuntimeError("enable"), None, None]
        with self.assertRaisesRegex(RuntimeError, "enable"):
            self.cli("--install")
        self.check_restored()

    def test_spaces_waits_for_bar_replacement_and_restore(self):
        spaces = self.m["SPACES"]
        native = "omarchy.workspaces"

        def listing(widget, stock):
            return json.dumps([{"id": spaces, "enabled": widget}, {"id": native, "enabled": stock}])

        responses = ["", listing(False, True), listing(True, True), listing(True, False),
                     "", listing(True, False), listing(False, True)]
        with patch("subprocess.check_output", side_effect=responses) as ipc, patch("time.sleep"):
            self.wait_shell({spaces}, {native})
            self.wait_shell({native}, {spaces})
        reload = ("omarchy-shell", "shell", "reloadPlugins")
        query = ("omarchy", "plugin", "list", "--json")
        self.assertEqual([call.args[0] for call in ipc.call_args_list],
                         [reload, query, query, query, reload, query, query])

    def test_spaces_must_render_on_right_after_activation(self):
        spaces = self.m["SPACES"]
        active = json.dumps([{"id": spaces, "enabled": True}])
        def slot(section, visible):
            return json.dumps([{"id": spaces, "section": section, "visible": visible, "itemVisible": True}])

        replies = ["", active, slot("left", True), active, slot("right", False),
                   active, slot("right", True)]
        with patch("subprocess.check_output", side_effect=replies) as ipc, patch("time.sleep"):
            self.wait_shell({spaces}, set(), verify_spaces=True)
        self.assertEqual(ipc.call_args.args[0], ("omarchy-shell", "shell", "debugBarGeometry"))
        self.m["run"].assert_not_called()

    def test_spaces_missing_from_bar_restarts_shell_only_once(self):
        spaces = self.m["SPACES"]
        active = json.dumps([{"id": spaces, "enabled": True}])
        clock = Mock(return_value=0)
        def advance(_):
            clock.return_value += 6

        with patch("subprocess.check_output", side_effect=[""] + [active, "[]"] * 10), \
                patch("time.monotonic", clock), patch("time.sleep", side_effect=advance):
            with self.assertRaisesRegex(RuntimeError, "Spaces is configured but not visible"):
                self.wait_shell({spaces}, set(), verify_spaces=True)
        self.m["run"].assert_called_once_with("omarchy", "restart", "shell")

    def test_slow_shell_does_not_restart_reload_or_roll_back(self):
        self.m["wait_shell"] = self.wait_shell
        reload = ("omarchy-shell", "shell", "reloadPlugins")
        listing = ("omarchy", "plugin", "list", "--json")
        busy = subprocess.CalledProcessError(1, listing, stderr="omarchy-shell is not responding\n")
        active = json.dumps([{"id": name, "enabled": True} for name in ("odock", "test.widget")])
        responses = ["", "[]", subprocess.TimeoutExpired(reload, 10), busy, "[]", active]
        with patch("subprocess.check_output", side_effect=responses) as ipc, patch("time.sleep"):
            self.cli("--install")
        self.assertEqual([call.args[0] for call in ipc.call_args_list],
                         [reload, listing, reload, listing, listing, listing])
        self.assertEqual(self.m["read"](self.m["ACTIVE"])["phase"], "installed")

    def test_shell_timeout_rolls_back_within_deadline(self):
        self.m["wait_shell"] = self.wait_shell
        busy = subprocess.CalledProcessError(1, "list", stderr="omarchy-shell is not responding")
        restored = json.dumps([{"id": "old.service", "enabled": True}])
        responses = iter(["", "[]", "", busy, busy, "", "[]", "", restored])
        clock = Mock(return_value=0)

        def respond(*args, **kwargs):
            response = next(responses)
            if response is busy:
                clock.return_value += kwargs["timeout"]
                raise busy
            return response

        self.m["SHELL_WAIT"] = 11
        with patch("subprocess.check_output", side_effect=respond) as ipc, \
                patch("time.monotonic", clock), patch("time.sleep"):
            with self.assertRaisesRegex(RuntimeError, "11 s.*not responding"):
                self.cli("--install")
        self.assertEqual(ipc.call_args_list[4].kwargs["timeout"], 1)
        self.check_restored()

    def test_shell_reports_plugins_still_out_of_sync(self):
        stale = json.dumps([{"id": "old.service", "enabled": True}])
        with patch("subprocess.check_output", side_effect=["", stale]), \
                patch("time.monotonic", side_effect=[0, 0, 0, 30, 30]), patch("time.sleep"):
            with self.assertRaisesRegex(RuntimeError, "Missing plugins.*odock.*Still active.*old.service"):
                self.wait_shell({"odock"}, {"old.service"})

    def test_shell_command_error_fails_immediately(self):
        error = subprocess.CalledProcessError(1, "reloadPlugins", stderr="Function not found.")
        with patch("subprocess.check_output", side_effect=error) as ipc:
            with self.assertRaisesRegex(RuntimeError, "Function not found"):
                self.wait_shell(set(), set())
        ipc.assert_called_once()

    def test_fresh_install_without_user_plugins_or_shell(self):
        (self.plugins / "odock/local").unlink()
        (self.plugins / "odock").rmdir()
        self.plugins.rmdir()
        self.m["DEFAULT_SHELL"] = self.home / "default.json"
        self.files["shell.json"].rename(self.m["DEFAULT_SHELL"])
        self.cli("--install")
        self.cli("--uninstall")
        self.assertFalse(self.plugins.exists())
        self.assertFalse(self.files["shell.json"].exists())

    def test_offline_recovery(self):
        self.cli("--install")
        marker = self.m["ACTIVE"]
        self.m["write"](marker, dict(self.m["read"](marker), phase="applying"))
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            self.cli("--install")
        self.m["wait_shell"].side_effect = OSError("offline")
        self.native.ctl.side_effect = OSError("offline")
        with contextlib.redirect_stderr(io.StringIO()) as stream:
            self.cli("--uninstall")
        self.assertIn("Log out", stream.getvalue())
        self.check_restored()

    def test_missing_plugin_backup_stops_before_overwriting(self):
        self.cli("--install")
        backup, = self.m["STORE"].glob("backup-*")
        (backup / "before/plugins").rename(backup / "displaced")
        with self.assertRaisesRegex(RuntimeError, "Plugin backup"):
            self.cli("--uninstall")
        self.assertTrue(self.m["ACTIVE"].exists())
        self.assertEqual((self.plugins / "odock/local").read_text(), "new")
        (backup / "displaced").rename(backup / "before/plugins")
        self.cli("--uninstall")
        self.check_restored()

    def test_dry_run(self):
        with patch.object(self.m["subprocess"], "run",
                          return_value=Mock(returncode=0, stdout="", stderr="")):
            self.cli("--dry-run")
            self.cli("--install-all", "--dry-run")
            self.cli("--reinstall-all", "--dry-run")
        self.m["install_packages"].assert_not_called()
        self.assertFalse(self.m["STORE"].exists())
        self.m["prepare"].assert_not_called()
        self.check_restored()

    def test_lockfile(self):
        rows = self.m["sources"]()
        self.assertEqual(len(rows), 26)
        shell = {name: repo for method, name, repo, _ in rows if method == "shell"}
        self.assertEqual(len(shell), 20)
        self.assertEqual(self.m["SPACES"], "tornikegomareli.spaces")
        self.assertEqual(shell[self.m["SPACES"]], "tornikegomareli/omarchy-spaces")
        self.assertEqual(shell[self.m["LAUNCHPAD"]], "AndyWeiBoan/omarchy-launchpad")
        self.assertEqual(len({row[2] for row in rows}), len(rows))

    def test_module_rejected_after_upgrade(self):
        load = runpy.run_path(str(ROOT / "profile/native.py"))["load"]
        self.m["write"](self.home / "abi.json", {"abi": "previous", "modules": ["example"]})
        load.__globals__["version"] = lambda: {"abiHash": "current"}
        with self.assertRaisesRegex(RuntimeError, "ABI"):
            load(self.home)

    def test_window_vs_app(self):
        actions = runpy.run_path(str(ROOT / "profile/desktop.py"))
        perform = actions["perform"]
        dispatch = Mock()
        perform.__globals__["dispatch"] = dispatch
        windows = [{"address": f"0x{i}", "class": app, "workspace": {"id": i, "name": str(i)}}
                   for i, app in enumerate(("browser", "browser", "editor"), 1)]
        perform("close", windows, "0x2")
        dispatch.assert_called_once_with(windows[1], "window.close")
        dispatch.reset_mock()
        perform("hide", windows, "0x2")
        self.assertEqual([c.args[0] for c in dispatch.call_args_list], windows[:2])
        windows[0]["workspace"]["name"] = "special:omafloat-hide-1"
        windows[1]["workspace"]["name"] = "special:minimized"
        windows[1]["tags"] = ["omarchy-minimized-from-2"]
        dispatch.reset_mock()
        perform("activate", windows, "0x1")
        self.assertEqual([c.args[1] for c in dispatch.call_args_list], ["window.move", "focus"])
        dispatch.reset_mock()
        perform("show-all", windows, "0x1")
        self.assertEqual([c.args[1] for c in dispatch.call_args_list],
                         ["window.move", "window.move", "window.tag", "focus"])

    def test_dock_brings_minimized_window_here(self):
        perform = runpy.run_path(str(ROOT / "profile/desktop.py"))["perform"]
        dispatch = Mock()
        perform.__globals__.update(dispatch=dispatch, ctl=lambda *_: '{"id":3}')
        window = {"address": "0x1", "class": "editor", "floating": True,
                  "workspace": {"name": "special:minimized", "id": -4},
                  "tags": ["omarchy-minimized-from-2"]}
        perform("activate", [window], "0x1")
        self.assertEqual([c.args[1] for c in dispatch.call_args_list],
                         ["window.move", "window.tag", "focus", "window.alter_zorder"])
        self.assertIn('"3"', dispatch.call_args_list[0].args[2])
        dispatch.reset_mock()
        perform("show-all", [window], "0x1")
        self.assertIn('"2"', dispatch.call_args_list[0].args[2])

    def test_quit_never_forces_exit(self):
        perform = runpy.run_path(str(ROOT / "profile/desktop.py"))["perform"]
        client = {"address": "0x1", "class": "org.example.Editor"}
        with patch("subprocess.run") as run:
            run.return_value.stdout = "preferences\n"
            perform("quit", [client], "0x1")
            run.assert_called_with(["notify-send", "OmaFloat", "Choose Quit from the application menu."])
            run.return_value.stdout = "quit\n"
            perform("quit", [client], "0x1")
            run.assert_called_with(["gapplication", "action", "org.example.Editor", "quit"], check=True)

    def test_patch_rejects_incompatible_menu(self):
        menu = self.home / "menu"
        menu.write_text("changed upstream")
        with self.assertRaisesRegex(RuntimeError, "incompatible"):
            self.m["adapt_menu"](menu)
        self.assertEqual(menu.read_text(), "changed upstream")

    def test_notification_and_switcher_adapters_refuse_drift(self):
        folder = self.home / "notify"
        for name in [*self.m["NOTIFY_UPSTREAM"], "Service.qml", "Switcher.qml"]:
            self.m["write"](folder / name, "import QtQuick\nchanged upstream\n")
        for adapter, target in ((self.m["adapt_notifications"], folder),
                                (self.m["adapt_switcher"], folder / "Switcher.qml")):
            with self.assertRaisesRegex(RuntimeError, "Incompatible"):
                adapter(target)
        for path in folder.iterdir():
            self.assertEqual(path.read_text(), "import QtQuick\nchanged upstream\n")

    def test_shell_theme_rejects_unknown_source(self):
        island = self.home / self.m["ISLAND"] / "Island.qml"
        self.m["write"](island, "changed upstream")
        with self.assertRaisesRegex(RuntimeError, "Incompatible shell theme"):
            self.m["shell_theme"].adapt(self.home, self.m["ISLAND"], self.m["LAUNCHPAD"])
        self.assertEqual(island.read_text(), "changed upstream")

    def test_adapters_apply_to_pinned_sources(self):
        upstream = Path(os.getenv("OMAFLOAT_PLUGIN_SOURCES") or "/nonexistent")
        if not upstream.is_dir():
            self.skipTest("Set OMAFLOAT_PLUGIN_SOURCES to a folder with the pinned plugins")
        for name in ("jovibe.notify-center", "zc.app-switcher", "odock", self.m["TOP_MENU"], self.m["ISLAND"], self.m["LAUNCHPAD"]):
            shutil.copytree(upstream / name, self.home / name, ignore=shutil.ignore_patterns(".git"))
        self.m["integrate"](self.home)
        self.assertIn('import "../../../omafloat/icons" as OmaFloat',
                      (self.home / "odock/Dock.qml").read_text())
        self.assertIn('import "../../../../omafloat/icons" as OmaFloat',
                      (self.home / self.m["ISLAND"] / "services/MusicService.qml").read_text())
        island = (self.home / self.m["ISLAND"] / "Island.qml").read_text()
        palette = (self.home / self.m["ISLAND"] / "components/Theme.qml").read_text()
        grid = (self.home / self.m["LAUNCHPAD"] / "Launchpad.qml").read_text()
        for key in ("peekOnTrackChange", "peekOnAgentDone", "autoExpandPermission", "ambient", "ambientAudio"):
            self.assertIn(f"{key}: false,", island)
        self.assertIn('island.peek("agent:" + request.agent', island)
        self.assertNotIn('island.openPage("timer", "alert")', island)
        self.assertIn('"alarm-symbolic"', island)
        dock_item = (self.home / "odock/DockItem.qml").read_text()
        self.assertNotIn("bounceAnim", dock_item)
        self.assertIn("id: launchTap", dock_item)
        self.assertIn("launchTap.pressed", dock_item)
        self.assertEqual(dock_item.count("cell.dock.activate(cell.modelData, cell.entry)"), 1)
        service = (self.home / "jovibe.notify-center/Service.qml").read_text()
        self.assertIn("if (dnd || quiet)", service)
        if shutil.which("node"):
            # Exercise the expression emitted into the staged QML.
            expression = service.split("const quiet = ", 1)[1].split("if (dnd || quiet)", 1)[0]
            subprocess.run(["node", "-e", """
                const assert = require("node:assert/strict");
                function quiet(urgency, overrides = {}, index = -1) {
                    const notification = {urgency};
                    const snapshot = {actionsJson:"[]", transient:false, url:"", ...overrides};
                    return (""" + expression + """);
                }
                assert.equal(quiet(0), true);
                for (const level of [1, 2, undefined]) assert.equal(quiet(level), false);
                for (const row of [{transient:true}, {url:"file:///tmp"}, {actionsJson:"[{}]"}])
                    assert.equal(quiet(0, row), false);
                assert.equal(quiet(0, {}, 0), false);
            """], check=True)
        self.assertIn("userConfig.appearance === undefined", island)
        self.assertIn("Commons.Style.reduceMotion ||", island)
        self.assertIn("island.userConfig.lightColor ??", island)
        self.assertIn("followShell ? Commons.Color.popups.text", palette)
        for text in (grid, palette):
            self.assertIn("Commons.Style.font.family", text)
            self.assertIn("Commons.Style.duration(", text)
        self.assertIn("tile.isSelected && !root.editMode ? Commons.Color.menu.selectedText", grid)
        self.assertIn("tile.isSelected && !root.editMode ? Commons.Color.menu.selectedBackground", grid)
        self.assertNotIn('color: "#ffffff"', grid)
        self.assertNotIn("Commons.Commons", grid)
        dock = (self.home / "odock/Dock.qml").read_text()
        preview = (self.home / "odock/Expose.qml").read_text()
        self.assertNotIn("card.modelData.setMinimized", preview)
        self.assertEqual(preview.count('expose.dock.omaAction("activate", card.modelData)'), 1)
        self.assertIn('root.omaAction("activate", wins[0])', dock)
        self.assertIn('win.setMinimized(false)', dock)
        self.assertIn('desktop.py", "activate", address', (self.home / "zc.app-switcher/Switcher.qml").read_text())
        self.assertNotIn('"#f5f5f7"', (self.home / "zc.app-switcher/Switcher.qml").read_text())

    def test_theme_colors_are_qualified_for_qt_6_12(self):
        widget = self.home / "p/Widget.qml"
        other = self.home / "p/Other.qml"
        self.m["write"](widget, "import QtQuick\nimport qs.Commons\n\nItem {\n"
                        "  color: Color.popups.text\n  border.color: Commons.Color.accent\n"
                        "  Connections { target: Color }\n}\n")
        self.m["write"](other, "import QtQuick\nItem { color: Color.transparent('red', 0.5) }\n")
        self.m["qualify_colors"](widget.parent)
        adapted = widget.read_text()
        self.assertIn("import qs.Commons\nimport qs.Commons as Commons\n", adapted)
        self.assertIn("color: Commons.Color.popups.text", adapted)
        self.assertIn("target: Commons.Color }", adapted)
        self.assertNotIn("Commons.Commons", adapted)
        self.m["qualify_colors"](widget.parent)
        self.assertEqual(widget.read_text(), adapted)
        self.assertNotIn("Commons", other.read_text())

    def test_desktop_preserves_minimized_windows(self):
        perform = runpy.run_path(str(ROOT / "profile/desktop.py"))["perform"]
        dispatch = Mock()
        perform.__globals__.update(dispatch=dispatch, ctl=lambda *_: '[{"activeWorkspace":{"id":1}}]')
        windows = [{"address": "0x1", "workspace": {"name": "1", "id": 1}},
                   {"address": "0x2", "workspace": {"name": "special:minimized", "id": -4}}]
        perform("desktop", windows)
        self.assertEqual(dispatch.call_count, 1)
        self.assertIn("desktop-1", dispatch.call_args.args[2])
        windows[0]["workspace"]["name"] = "special:omafloat-desktop-1"
        perform("desktop", windows)
        self.assertEqual(dispatch.call_count, 2)
        self.assertIn('"1"', dispatch.call_args.args[2])
