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
        self.native = self.m["native"]
        self.enterContext(patch("os.geteuid", return_value=1000))
        self.enterContext(patch.object(self.native, "modules", return_value={}))
        self.enterContext(patch.object(self.native, "ctl", return_value='[""]'))
        self.loader = self.enterContext(patch.object(self.native, "load"))
        self.files = self.m["FILES"]
        for key in ["bindings.lua", "default.lua", "hyprland.lua"]:
            self.m["write"](self.files[key], "-- user data\n")
        self.m["write"](self.files["shell.json"], {
            "plugins": [{"id": "old.service"}],
            "dock": {"visibility": "off", "pinned": ["firefox"]},
            "bar": {"id": "old.bar", "layout": {"left": [{"id": "old.widget"}, {"id": "omarchy.clock"}]}},
            "disabledPlugins": ["omarchy.background"]})
        self.old = {k: p.read_bytes() for k, p in self.files.items() if p.exists()}
        self.plugins = self.m["PLUGINS"]
        self.m["write"](self.plugins / "odock/local", "old version, dirty")
        self.inventory = {"active": ["old.service"], "third_party": ["old.service"], "native": {},
                          "hyprland": {"abiHash": "test"}}
        self.packages = self.m["install_packages"]
        self.m.update(inventory=lambda: self.inventory, preflight=Mock(), wait_shell=Mock(),
                      install_packages=Mock(),
                      run=Mock(), prepare=Mock(side_effect=self.prepare))

    def prepare(self, stage, rows, abi):
        self.m["write"](stage / "plugins/odock/local", "new")
        self.m["write"](stage / "profile/abi.json", {"modules": []})
        return [{"id": "odock", "kinds": ["panel"]},
                {"id": "test.widget", "kinds": ["service", "bar-widget"]}]

    def cli(self, *commands):
        with patch.object(sys, "argv", ["omafloat", *commands]):
            self.m["main"]()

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

    @unittest.skipUnless(shutil.which("lua"), "Lua necessário para verificar os atalhos")
    def test_lua_only_super_l_changes_layout(self):
        self.m["write"](self.plugins / "zc.app-switcher/hyprland.lua", "-- stub")
        script = """
        local calls = {}
        local noop = function() end
        hl = {plugin={}, config=noop, gesture=noop, on=noop,
              unbind=function(key) calls[key] = "removed" end}
        o = {bind=noop, rebind=function(key, _, cmd) calls[key]=cmd end,
             workspace_mode=function(spec) return spec.default end}
        dofile("profile/profile.lua")
        assert(calls["SUPER + L"]:find("omafloat/layout.py", 1, true))
        assert(calls["SUPER + ALT + L"] == "removed")
        assert(calls.XF86Display == "removed")
        assert(calls["SUPER + T"] == nil)
        assert(not pcall(o.workspace_mode, {workspace="9", mode="scrolling"}))
        assert(o.workspace_mode({default="floating"}) == "floating")
        """
        subprocess.run(["lua", "-"], cwd=ROOT, text=True, input=script, check=True)

    @unittest.skipUnless(shutil.which("lua"), "Lua necessário para verificar os gestos")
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
        assert(keys["SUPER + grave"] and keys["SUPER + D"] and keys["SUPER + SHIFT + grave"])
        """
        subprocess.run(["lua", "-"], cwd=ROOT, text=True, input=script, check=True)

    @unittest.skipUnless(shutil.which("lua"), "Lua necessário para verificar as decorações")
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
        assert(rules[1]["hyprbars:title_color"] == "rgba(11223380)")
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

    @unittest.skipUnless(shutil.which("lua"), "Lua necessário para verificar o encaixe")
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
                patch.object(tools, "services"):
            self.cli("--install-all")
        groups, = self.m["install_packages"].call_args.args
        self.assertEqual(groups, {"core", *tools.catalog()})
        backup, = self.m["STORE"].glob("backup-*")
        self.assertEqual(set(self.m["read"](backup / "inventory.json")["integrations"]),
                         set(tools.catalog()))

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
        with self.assertRaisesRegex(RuntimeError, "Instale"):
            self.cli("--effects", "reduced")
        self.cli("--install")
        marker = self.m["STORE"] / "reduced-effects"
        self.cli("--effects", "reduced")
        self.assertTrue(marker.exists())
        self.cli("--effects", "full")
        self.assertFalse(marker.exists())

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
            self.assertEqual(layout.toggle(self.m["STATE"]), "Flutuante")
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
        with self.assertRaisesRegex(RuntimeError, "gerenciável"):
            self.cli("--install")
        self.assertTrue(link.is_symlink())
        self.check_restored()

    def test_optionals(self):
        tools = self.m["integrations"]
        self.assertEqual(len(tools.catalog()), 10)
        with patch.object(tools, "local", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "externa"):
                self.cli("--install", "--with", "yabridge")
            with self.assertRaisesRegex(ValueError, "desconhecida"):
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
            with self.assertRaisesRegex(RuntimeError, "existente"):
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
            with self.assertRaisesRegex(ValueError, "prefixo Wine"):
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
        self.cli("--install")
        self.m["prepare"].assert_called_once()
        cfg = self.m["read"](self.files["shell.json"])
        self.assertEqual(cfg["plugins"], [{"id": "odock", "items": [{"desktop": "firefox"}]}])
        self.assertEqual(cfg["bar"]["layout"]["left"], [{"id": "omarchy.clock"}])
        self.assertEqual(cfg["bar"]["layout"]["right"], [{"id": "test.widget"}])
        self.assertEqual(set(cfg["disabledPlugins"]), {"omarchy.background", "omarchy.notifications",
                                                       "omarchy.dock", "omarchy.audio"})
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
        with self.assertRaisesRegex(RuntimeError, "interrompida"):
            self.cli("--install")
        self.m["wait_shell"].side_effect = OSError("offline")
        self.native.ctl.side_effect = OSError("offline")
        with contextlib.redirect_stderr(io.StringIO()) as stream:
            self.cli("--uninstall")
        self.assertIn("Reinicie", stream.getvalue())
        self.check_restored()

    def test_missing_plugin_backup_stops_before_overwriting(self):
        self.cli("--install")
        backup, = self.m["STORE"].glob("backup-*")
        (backup / "before/plugins").rename(backup / "displaced")
        with self.assertRaisesRegex(RuntimeError, "Backup dos plugins"):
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
        self.m["install_packages"].assert_not_called()
        self.assertFalse(self.m["STORE"].exists())
        self.m["prepare"].assert_not_called()
        self.check_restored()

    def test_lockfile(self):
        rows = self.m["sources"]()
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(method == "shell" for method, *_ in rows), 18)
        self.assertEqual(len({row[2] for row in rows}), 24)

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
            self.assertEqual(run.call_args.args[0][0], "notify-send")
            run.return_value.stdout = "quit\n"
            perform("quit", [client], "0x1")
            run.assert_called_with(["gapplication", "action", "org.example.Editor", "quit"], check=True)

    def test_patch_rejects_incompatible_menu(self):
        menu = self.home / "menu"
        menu.write_text("changed upstream")
        with self.assertRaisesRegex(RuntimeError, "incompatível"):
            self.m["adapt_menu"](menu)
        self.assertEqual(menu.read_text(), "changed upstream")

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
