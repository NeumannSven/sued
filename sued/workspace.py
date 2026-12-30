"""Document state and small workspace dialogs."""

from pathlib import Path

from rich.text import Text
from textual.containers import Vertical
from textual.widgets import Button, Input, Label, Tab, TextArea

from .panels import Panel
from .storage import replace_checked


class Document:
    def __init__(self, number: int, path: Path | None):
        self.path = path.resolve() if path else None
        self.original = None
        if self.path and self.path.exists():
            if not self.path.is_file():
                raise ValueError("Bitte eine reguläre Datei auswählen")
            self.original = self.path.read_bytes()
        self.saved = (self.original or b"").decode("utf-8")
        if "\0" in self.saved:
            raise ValueError("Binärdatei kann nicht bearbeitet werden")
        self.area = TextArea(self.saved, show_line_numbers=True)
        self.number = number
        self.tab = Tab(Text(self.title), id=f"doc-{number}")

    @property
    def dirty(self):
        return self.area.text != self.saved

    @property
    def title(self):
        name = self.path.name if self.path else f"Entwurf {self.number}"
        return ("● " if self.dirty else "") + name

    def save(self, path: Path):
        data = self.area.text.encode("utf-8")
        if path == self.path and self.original is not None:
            replace_checked(path, self.original, data)
        else:
            with path.open("xb") as stream:
                stream.write(data)
        self.path = path
        self.original = data
        self.saved = self.area.text


class Choices(Panel):
    def __init__(self, title: str, items: dict[str, str]):
        super().__init__()
        self.heading = title
        self.items = items

    def compose(self):
        with Vertical():
            yield Label(self.heading, markup=False)
            for key, label in self.items.items():
                yield Button(Text(label), id=key)

    def on_button_pressed(self, event: Button.Pressed):
        event.stop()
        self.dismiss(event.button.id)


class FileName(Panel):
    def compose(self):
        with Vertical():
            yield Label("Speichern unter · neuer Dateiname")
            yield Input(placeholder="Pfad oder Dateiname", id="filename")
            yield Button("Speichern", id="write")

    def on_button_pressed(self, event: Button.Pressed):
        event.stop()
        self.submit()

    def on_input_submitted(self):
        self.submit()

    def submit(self):
        value = self.query_one(Input).value
        if value.strip():
            self.dismiss(Path(value).expanduser().resolve())
