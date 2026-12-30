import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from sued import ActionRegistry, PluginManager
from sued.ui import Editor


class SuedTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "demo.py"
        self.actions = ActionRegistry()
        self.plugins = PluginManager(self.actions)
        self.write_plugin("str.upper")
        self.plugins.load(self.path)

    def write_plugin(self, function):
        self.path.write_text(f"def activate(a): a.register('demo.run', {function})")

    def test_conflict(self):
        other = self.path.with_name("other.py")
        other.write_bytes(self.path.read_bytes())
        with self.assertRaises(ValueError):
            self.plugins.load(other)
        self.assertEqual(self.actions.execute("demo.run", "a"), "A")

    def test_cli(self):
        cmd = [sys.executable, "-m", "sued", "action"]
        result = subprocess.check_output(cmd + ["example.hello", "Sven"])
        self.assertEqual(result, b"Hallo, Sven!")
        bad = subprocess.run(cmd + ["missing.action", ""], capture_output=True)
        self.assertNotEqual(bad.returncode, 0)

    async def test_live_editor(self):
        file = self.path.with_suffix(".txt")
        app = Editor(self.plugins, self.path, file)
        async with app.run_test() as pilot:
            await pilot.press("a", "f2", "enter")
            self.assertEqual(app.area.text, "A")
            self.path.write_text("invalid !")
            await pilot.press("f5")
            self.assertEqual(self.actions.execute("demo.run", "a"), "A")
            self.write_plugin("str.lower")
            await pilot.press("f5", "f2", "enter", "ctrl+s")
            self.assertEqual(file.read_text(), "a")
            await pilot.press("f6")
            self.assertEqual(app.options.option_count, 0)
            self.assertEqual(list(self.actions), [])
            await pilot.press("f5")
            self.assertEqual(app.options.option_count, 1)

    async def test_unsaved_changes(self):
        app = Editor(self.plugins, self.path)
        async with app.run_test() as pilot:
            await pilot.press("x", "ctrl+q")
            self.assertEqual(app.confirm_text, "x")
            self.assertTrue(app.is_running)

    def test_stop_restart_and_conflict(self):
        self.plugins.stop(self.path)
        self.write_plugin("str.lower")
        other = self.path.with_name("other.py")
        other.write_bytes(self.path.read_bytes())
        self.plugins.load(other)
        with self.assertRaises(ValueError):
            self.plugins.start(self.path)
        self.assertEqual(self.plugins.status(self.path), "gestoppt")
        self.assertEqual(self.actions.execute("demo.run", "A"), "a")
        self.plugins.unload(other)
        self.plugins.start(self.path)
        self.assertEqual(self.actions.execute("demo.run", "a"), "A")
        self.plugins.load(self.path)
        self.assertEqual(self.actions.execute("demo.run", "A"), "a")

    def test_invalid_keymap(self):
        from sued.keymap import read_keymap

        config = self.path.with_suffix(".toml")
        for entry in ['"ctrl+s"="demo.run"', 'f8="missing.id"',
                      'F8="demo.run"\nf8="demo.run"', 'a="demo.run"']:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                config.write_text("[keymap]\n" + entry)
                read_keymap(config, self.actions)

    async def test_plugin_menu_and_toolbar(self):
        from sued.keymap import read_keymap
        from sued.panels import Inspector

        other = self.path.with_name("other.py")
        other.write_text('def activate(a): a.register("demo.lower", str.lower, button="Lower")')
        self.plugins.load(other)
        config = self.path.with_suffix(".toml")
        config.write_text('[keymap]\nf8="demo.run"')
        app = Editor(self.plugins, [self.path, other], keymap=read_keymap(config, self.actions))
        async with app.run_test(size=(100, 32)) as pilot:
            await pilot.press("a", "f8")
            self.assertEqual(app.area.text, "A")
            await pilot.click("#toolbar Button")
            self.assertEqual(app.area.text, "a")
            await pilot.press("f2", "down", "f3")
            self.assertIsInstance(app.screen, Inspector)
            self.assertIn(str(other), app.screen.details)
            await pilot.press("escape", "f4", "down")
            await pilot.click("#stop")
            await pilot.pause()
            self.assertEqual(self.plugins.status(other), "gestoppt")
            self.assertFalse(app.toolbar.display)
            await pilot.press("f8")
            self.assertEqual(app.area.text, "A")
            await pilot.press("f4")
            await pilot.click("#start")
            await pilot.pause()
            self.assertTrue(app.toolbar.display)
            await pilot.press("f6")
            self.assertEqual(self.plugins.status(other), "entladen")
            self.assertFalse(app.toolbar.display)

    async def test_source_context(self):
        from sued.panels import SourceEditor, Inspector

        source = 'def activate(a): a.register("demo.run", str.upper, button="Upper")'
        self.path.write_text(source)
        self.plugins.load(self.path)
        app = Editor(self.plugins, self.path)
        async with app.run_test(size=(100, 32)) as pilot:
            await pilot.press("a")
            await pilot.click("#toolbar Button", offset=(3, 1), button=3)
            self.assertIsInstance(app.screen, Inspector)
            self.assertEqual(app.area.text, "a")
            await pilot.click("#edit-source")
            await pilot.pause()
            panel = app.screen
            self.assertIsInstance(panel, SourceEditor)
            panel.editor.load_text("invalid !")
            await pilot.press("ctrl+s")
            self.assertIs(app.screen, panel)
            self.assertEqual(self.path.read_text(), source)
            self.assertEqual(self.actions.execute("demo.run", "a"), "A")
            updated = source.replace("upper", "lower").replace("Upper", "Lower")
            panel.editor.load_text(updated)
            await pilot.press("ctrl+s")
            await pilot.pause()
            self.assertEqual(self.path.read_text(), updated)
            self.assertEqual(app.area.text, "a")
            self.assertEqual(self.actions.buttons["demo.run"], "Lower")
            self.assertEqual(self.actions.execute("demo.run", "A"), "a")

    async def test_context_assign_clear(self):
        from sued.keymap import read_keymap
        from sued.panels import Inspector

        config = self.path.with_suffix(".toml")
        config.write_text("# Keep\n[keymap]\nf8='demo.run'\n[other]\nopt=1\n")
        app = Editor(self.plugins, self.path, keymap=read_keymap(config, self.actions),
                     keymap_path=config)
        async with app.run_test() as pilot:
            await pilot.press("a")
            await pilot.click("ActionList", offset=(3, 1), button=3)
            self.assertIsInstance(app.screen, Inspector)
            self.assertEqual(app.area.text, "a")
            await pilot.click("#shortcut")
            await pilot.press("f", "9", "enter")
            await pilot.pause()
            self.assertEqual(read_keymap(config, self.actions), {"f9": "demo.run"})
            self.assertIn("# Keep", config.read_text())
            self.assertIn("opt=1", config.read_text())
            await pilot.press("f8")
            self.assertEqual(app.area.text, "a")
            await pilot.press("f9")
            self.assertEqual(app.area.text, "A")
            await pilot.press("f3")
            await pilot.click("#clear")
            await pilot.pause()
            self.assertEqual(app.shortcuts, {})
            self.assertEqual(read_keymap(config, self.actions), {})

    def test_external_source_change(self):
        original = self.path.read_bytes()
        self.write_plugin("str.lower")
        with self.assertRaises(ValueError):
            self.plugins.save_source(self.path, original, original.decode())
        self.assertIn("str.lower", self.path.read_text())
        self.assertEqual(self.actions.execute("demo.run", "a"), "A")

    async def test_custom_menu(self):
        path = Path(__file__).resolve().parents[1] / "sued" / "example.py"
        self.plugins.load(path)
        app = Editor(self.plugins, path)
        async with app.run_test() as pilot:
            await pilot.press("a")
            await pilot.click("#toolbar Button", offset=(2, 1), button=3)
            from textual.widgets import Button
            item = next(b for b in app.screen.query(Button) if b.name == "example.shout")
            await pilot.click(item)
            await pilot.pause()
            self.assertEqual(app.area.text, "HALLO, A!")
            await pilot.press("f6")
            self.assertEqual(self.actions.menus, {})

    async def test_workspace_tabs(self):
        path = self.path.with_suffix(".txt")
        app = Editor(self.plugins, self.path, path)
        async with app.run_test(size=(110, 30)) as pilot:
            await pilot.press("a")
            await pilot.click("#files")
            await pilot.click("#new")
            await pilot.pause()
            self.assertEqual(len(app.docs), 2)
            await pilot.press("b", "ctrl+t")
            self.assertEqual(app.area.text, "a")
            await pilot.press("ctrl+s")
            self.assertEqual(path.read_text(), "a")
            await pilot.click("#doc-2")
            self.assertEqual(app.area.text, "b")
            await pilot.click("#files")
            await pilot.click("#close_tab")
            await pilot.click("#cancel")
            self.assertEqual(app.area.text, "b")
            await pilot.press("ctrl+s")
            target = self.path.with_name("new.txt")
            app.screen.query_one("#filename").value = str(target)
            await pilot.press("enter")
            self.assertEqual(target.read_text(), "b")
            await app.action_close_tab()
            self.assertEqual(app.area.text, "a")
            target.write_text("external")
            await app.open_document(path)
            self.assertEqual(len(app.docs), 1)
            path.write_text("external")
            await pilot.press("x", "ctrl+s")
            self.assertEqual(path.read_text(), "external")
            self.assertTrue(app.current.dirty)

    async def test_workspace_plugin_views(self):
        self.actions.register("demo.stats", lambda text: str(len(text)), window="Länge")
        self.actions.register("demo.trim", str.strip, dialog="Kürzen?")
        app = Editor(self.plugins, self.path)
        async with app.run_test() as pilot:
            await pilot.press("a", "space", "f2", "down", "enter")
            self.assertTrue(app.output.display)
            self.assertEqual(app.area.text, "a ")
            await pilot.click("#hide-output")
            self.assertFalse(app.output.display)
            await pilot.press("f2", "down", "enter")
            await pilot.click("#cancel")
            self.assertEqual(app.area.text, "a ")
            app.action_transform("demo.trim")
            await pilot.pause()
            await pilot.click("#apply")
            self.assertEqual(app.area.text, "a")

    async def test_workspace_explorer(self):
        app = Editor(self.plugins, self.path)
        app.explorer.path = self.path.parent
        async with app.run_test() as pilot:
            await pilot.press("ctrl+o")
            self.assertTrue(app.explorer.display)
            await pilot.pause()
            await pilot.press("down", "enter")
            await pilot.pause()
            self.assertEqual(app.current.path, self.path)
            self.assertEqual(app.area.text, self.path.read_text())
            await pilot.press("ctrl+n")
            self.assertEqual(len(app.docs), 3)

    async def test_workspace_start_and_undo(self):
        second = self.path.with_name("second.txt")
        app = Editor(self.plugins, self.path, self.path, extra_files=(second, self.path))
        async with app.run_test() as pilot:
            await pilot.pause()
            self.assertEqual(len(app.docs), 2)
            self.assertEqual(app.current.path, self.path)
            await pilot.press("ctrl+t", "a")
            await pilot.click("#edit")
            await pilot.click("#undo")
            await pilot.pause()
            self.assertEqual(app.area.text, "")
            await pilot.press("b", "ctrl+t", "ctrl+q")
            self.assertTrue(app.is_running)
            await pilot.press("ctrl+t")
            self.assertEqual(app.area.text, "b")
