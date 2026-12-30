from pathlib import Path

from rich.text import Text
from textual.containers import Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Label, OptionList, Input, TextArea

from .core import PluginManager
from .keymap import assign


class Panel(ModalScreen):
    DEFAULT_CSS = """
    Panel { align: center middle; }
    Panel > Vertical, Panel > VerticalScroll {
        width: 64; max-width: 95%; height: auto; max-height: 90%;
        padding: 1 2; background: $surface; border: round $accent;
    }
    Panel OptionList { width: 100%; height: auto; max-height: 9; }
    Panel Button { width: 100%; height: 1; border: none; }
    Panel Label { margin-bottom: 1; }
    """
    BINDINGS = [("escape", "cancel", "Zurück")]

    def action_cancel(self):
        self.dismiss()


class Inspector(Panel):
    def __init__(self, details, name, path, shortcuts, keymap_path, items):
        super().__init__()
        self.details = details
        self.items = items
        self.name_id = name
        self.path = path
        self.shortcuts = shortcuts
        self.keymap_path = keymap_path

    def compose(self):
        with VerticalScroll():
            yield Label(self.details, markup=False)
            yield Button("Aktion ausführen", id="execute")
            for label, target in self.items.items():
                yield Button(Text(label), name=target)
            yield Button("Python bearbeiten", id="edit-source", disabled=self.path is None)
            yield Input(placeholder="Kürzel, z. B. f8 oder ctrl+g", id="shortcut")
            scope = "Datei" if self.keymap_path else "Sitzung"
            yield Button(f"Kürzel ersetzen · {scope}", id="assign")
            yield Button("Kürzel entfernen", id="clear")
            yield Button("Schließen · Esc", id="close")

    def on_input_submitted(self):
        self.change_key(self.query_one(Input).value)

    def change_key(self, value):
        if value is not None and not value.strip():
            self.notify("Bitte ein Kürzel eingeben", severity="warning")
            return
        try:
            keys = assign(self.keymap_path, self.shortcuts, self.name_id, value or "")
        except Exception as error:
            self.notify(str(error), severity="error", markup=False)
            return
        self.dismiss(keys)

    def on_button_pressed(self, event: Button.Pressed):
        event.stop()
        if event.button.name:
            self.dismiss(("run", event.button.name))
            return
        op = event.button.id
        if op == "assign":
            self.change_key(self.query_one(Input).value)
        elif op == "clear":
            self.change_key(None)
        else:
            self.dismiss(op)


class SourceEditor(Panel):
    DEFAULT_CSS = """
    SourceEditor > Vertical { width: 95%; height: 95%; }
    SourceEditor TextArea { width: 100%; height: 1fr; }
    """

    def __init__(self, plugins, path, bound):
        super().__init__()
        self.plugins = plugins
        self.path = path
        self.bound = bound
        self.original = path.read_bytes()
        self.editor = TextArea(self.original.decode("utf-8"), show_line_numbers=True)
        self.discard = None

    def compose(self):
        with Vertical():
            yield Label(str(self.path), markup=False)
            yield self.editor
            yield Button("Speichern und neu laden", id="apply-source", variant="primary")
            yield Button("Abbrechen · Esc", id="cancel")

    def action_cancel(self):
        text = self.editor.text
        if text != self.original.decode("utf-8") and self.discard != text:
            self.discard = text
            self.notify("Erneut Esc zum Verwerfen", severity="warning")
            return
        self.dismiss()

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "cancel":
            self.action_cancel()
            return
        self.save_source()

    def save_source(self):
        try:
            self.plugins.save_source(self.path, self.original, self.editor.text, self.bound)
        except (Exception, SystemExit) as error:
            self.notify(str(error), severity="error", markup=False)
            return
        self.dismiss(self.path)


class PluginMenu(Panel):
    def __init__(self, plugins: PluginManager, paths: list[Path], current: Path):
        super().__init__()
        self.paths = paths
        self.entries = OptionList(*(Text(f"{plugins.status(p):10} {p}") for p in paths))
        self.entries.highlighted = paths.index(current)

    def compose(self):
        with Vertical():
            yield Label("Plugins · mit Esc zurück")
            yield self.entries
            yield Button("Starten", id="start")
            yield Button("Stoppen", id="stop")
            yield Button("Neu laden", id="load")
            yield Button("Entladen", id="unload")

    def on_button_pressed(self, event: Button.Pressed):
        if self.entries.highlighted is not None:
            self.dismiss((self.paths[self.entries.highlighted], event.button.id))

    def on_option_list_option_selected(self, event: OptionList.OptionSelected):
        event.stop()
        self.query_one("#start").focus()
