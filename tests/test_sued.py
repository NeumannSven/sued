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
