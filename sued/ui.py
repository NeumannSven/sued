from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Footer, Header, OptionList, TextArea

from .core import PluginManager


class Editor(App):
    TITLE = "SUED"
    CSS = """
    TextArea { width: 1fr; border: round $primary; }
    OptionList { width: 25; border: round $secondary; }
    OptionList:focus { border: heavy $accent; }
    """
    BINDINGS = [
        Binding("ctrl+s", "save", "Speichern", priority=True),
        ("f2", "choose", "Aktionen"),
        ("f5", "reload", "Neu laden"),
        Binding("f6", "unload", "Entladen", priority=True),
        Binding("ctrl+q", "close_editor", "Ende", priority=True),
    ]

    def __init__(self, plugins: PluginManager, plugin: Path, file: Path | None = None):
        super().__init__()
        self.plugins = plugins
        self.plugin = plugin
        self.file = file
        self.saved = file.read_text(encoding="utf-8") if file and file.exists() else ""
        self.area = TextArea(self.saved, show_line_numbers=True)
        self.options = OptionList(*plugins.actions)
        self.confirm_text = None
        self.sub_title = str(file or "Entwurf · ohne Datei")

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal():
            yield self.area
            yield self.options
        yield Footer()

    def on_mount(self):
        self.options.border_title = "Aktionen"
        self.area.focus()

    def action_choose(self):
        self.options.focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected):
        try:
            result = self.plugins.actions.execute(str(event.option.prompt), self.area.text)
            self.area.replace(result, (0, 0), self.area.document.end)
        except Exception as error:
            self.notify(str(error), severity="error", markup=False)
        self.area.focus()

    def refresh_actions(self):
        self.options.clear_options().add_options(list(self.plugins.actions))
        if self.options.option_count:
            self.options.highlighted = 0

    def action_reload(self):
        try:
            self.plugins.load(self.plugin)
        except Exception as error:
            self.notify(str(error), severity="error", markup=False)
            return
        self.refresh_actions()
        self.notify("Plugin geladen")

    def action_unload(self):
        self.plugins.unload(self.plugin)
        self.refresh_actions()
        self.notify("Plugin entladen")

    def action_save(self):
        if not self.file:
            self.notify("Zum Speichern mit sued edit DATEI starten", severity="warning")
            return
        try:
            self.file.write_text(self.area.text, encoding="utf-8")
        except OSError as error:
            self.notify(str(error), severity="error", markup=False)
            return
        self.saved = self.area.text
        self.notify("Gespeichert")

    def action_close_editor(self):
        if self.area.text != self.saved and self.confirm_text != self.area.text:
            self.confirm_text = self.area.text
            self.notify("Erneut Strg+Q zum Verwerfen", severity="warning")
            return
        self.exit()
