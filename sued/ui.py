from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, HorizontalScroll
from textual.widgets import Button, Footer, Header, OptionList, TextArea

from textual.containers import Container
from textual.widgets import DirectoryTree, Tabs, Tab, Static

from .workspace import Choices, Document, FileName
from .core import PluginManager
from .panels import Inspector, Panel, PluginMenu, SourceEditor


class ActionButton(Button):
    def on_click(self, event):
        if event.button == 3:
            event.prevent_default()
            event.stop()
            self.app.inspect_name(self.name)


class ActionList(OptionList):
    def on_click(self, event):
        if event.button == 3:
            event.prevent_default()
            event.stop()
            index = event.style.meta.get("option")
            if index is not None:
                self.highlighted = index
                self.app.action_inspect_action()


class Editor(App):
    TITLE = "SUED"
    CSS = """
    #menubar { height: 1; background: $boost; }
    #menubar Button { height: 1; border: none; min-width: 10; width: auto; }
    #documents { width: 1fr; }
    DirectoryTree { width: 28; border: round $secondary; }
    #output { height: 5; border: round $accent; }
    #output Static { width: 1fr; overflow-y: auto; }
    #output Button { min-width: 5; }
    #toolbar { height: 3; }
    #toolbar Button { margin-right: 1; }
    TextArea { width: 1fr; border: round $primary; }
    OptionList { width: 25; border: round $secondary; }
    OptionList:focus { border: heavy $accent; }
    """
    BINDINGS = [
        ("ctrl+n", "new", "Neu"),
        ("ctrl+o", "explorer", "Dateien"),
        ("ctrl+t", "next_tab", "Tab"),
        ("alt+d", "files", "Datei"),
        Binding("ctrl+s", "save", "Speichern", priority=True),
        ("f2", "choose", "Aktionen"),
        ("f3", "inspect_action", "Kontext"),
        ("f4", "plugins_menu", "Plugins"),
        ("f5", "reload", "Neu laden"),
        Binding("f6", "unload", "Entladen", priority=True),
        Binding("ctrl+q", "close_editor", "Ende", priority=True),
    ]

    def __init__(self, plugins: PluginManager, plugin: Path | list[Path],
                 file: Path | None = None, *, keymap: dict[str, str] | None = None,
                 keymap_path: Path | None = None, extra_files: tuple[Path, ...] = ()):
        super().__init__()
        self.plugins = plugins
        self.paths = [plugin] if isinstance(plugin, Path) else plugin
        self.plugin = self.paths[0]
        self.keymap_path = keymap_path
        self.shortcuts = keymap or {}
        self.toolbar = HorizontalScroll(id="toolbar")
        self.extra_files = extra_files
        self.counter = 1
        self.current = Document(1, file)
        self.docs = {self.current.tab.id: self.current}
        self.tabs = Tabs(self.current.tab)
        self.explorer = DirectoryTree(Path.cwd(), id="explorer")
        self.explorer.display = False
        self.explorer.border_title = "Dateien"
        self.output = Horizontal(Static(markup=False), Button("×", id="hide-output"), id="output")
        self.output.display = False
        self.options = ActionList(*plugins.actions)
        self.confirm_text = None
        self.sub_title = str(self.current.path or self.current.title)

    @property
    def area(self):
        return self.current.area

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="menubar"):
            yield Button("Datei", id="files")
            yield Button("Bearbeiten", id="edit")
            yield Button("Ansicht", id="view")
            yield Button("Plugins", id="plugins")
        yield self.toolbar
        yield self.tabs
        with Horizontal():
            yield self.explorer
            with Container(id="documents"):
                yield self.area
            yield self.options
        yield self.output
        yield Footer()

    def on_key(self, event):
        if not isinstance(self.screen, Panel) and event.key in self.shortcuts:
            event.stop()
            event.prevent_default()
            self.action_transform(self.shortcuts[event.key])

    async def on_mount(self):
        await self.refresh_toolbar()
        self.options.border_title = "Aktionen"
        if self.extra_files:
            self.call_after_refresh(self.open_remaining)
        self.area.focus()

    async def open_remaining(self):
        first = self.current
        for path in self.extra_files:
            await self.open_document(path)
        self.activate_doc(first)

    def action_choose(self):
        self.options.focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected):
        self.action_transform(str(event.option.prompt))

    def action_transform(self, name: str):
        prompt = self.plugins.actions.dialogs.get(name)
        if prompt:
            self.push_screen(Choices(prompt, {"cancel": "Abbrechen", "apply": "Ausführen"}),
                             lambda op: self.execute_action(name) if op == "apply" else None)
        else:
            self.execute_action(name)

    def execute_action(self, name):
        try:
            result = self.plugins.actions.execute(name, self.area.text)
            title = self.plugins.actions.windows.get(name)
            if title:
                self.output.border_title = title
                self.output.query_one(Static).update(result)
                self.output.display = True
            else:
                self.area.replace(result, (0, 0), self.area.document.end)
        except Exception as error:
            self.notify(str(error), severity="error", markup=False)
        self.area.focus()

    def refresh_actions(self):
        self.options.clear_options().add_options(list(self.plugins.actions))
        if self.options.option_count:
            self.options.highlighted = 0

    async def refresh_toolbar(self):
        self.output.display = False
        await self.toolbar.remove_children()
        buttons = self.plugins.actions.buttons
        self.toolbar.display = bool(buttons)
        if buttons:
            await self.toolbar.mount(*(ActionButton(Text(label), name=name)
                                       for name, label in buttons.items()))

    async def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "hide-output":
            self.output.display = False
            self.area.focus()
        elif event.button.id == "files":
            self.action_files()
        elif event.button.id == "plugins":
            self.action_plugins_menu()
        elif event.button.id == "edit":
            self.menu("Bearbeiten", {"undo": "Rückgängig", "redo": "Wiederholen",
                                    "choose": "Aktionen · F2"})
        elif event.button.id == "view":
            self.menu("Ansicht", {"explorer": "Dateiexplorer · Strg+O",
                                  "next_tab": "Nächster Tab · Strg+T",
                                  "close_tab": "Tab schließen"})
        if event.button.name:
            self.action_transform(event.button.name)

    def action_inspect_action(self):
        index = self.options.highlighted
        if index is None:
            return
        name = str(self.options.get_option_at_index(index).prompt)
        self.inspect_name(name)

    def inspect_name(self, name):
        path = self.plugins.source(name)
        keys = ", ".join(k for k, v in self.shortcuts.items() if v == name)
        label = self.plugins.actions.buttons.get(name, "–")
        details = f"{name}\nQuelle: {path or 'SUED'}\nTaste: {keys or '–'}\nButton: {label}"

        def selected(result):
            if isinstance(result, dict):
                self.shortcuts = result
                self.area.focus()
            elif isinstance(result, tuple):
                self.action_transform(result[1])
            elif result == "execute":
                self.action_transform(name)
            elif result == "edit-source" and path:
                if any(doc.path == path for doc in self.docs.values()):
                    self.notify("Plugin ist bereits das Hauptdokument. Speichern und F5 drücken.")
                    return
                try:
                    editor = SourceEditor(self.plugins, path, self.shortcuts.values())
                except (OSError, UnicodeError) as error:
                    self.notify(str(error), severity="error", markup=False)
                    return
                self.push_screen(editor, self.source_saved)

        items = self.plugins.actions.menus.get(name, {})
        menu = Inspector(details, name, path, self.shortcuts, self.keymap_path, items)
        self.push_screen(menu, selected)

    async def source_saved(self, path):
        if path:
            self.plugin = next(p for p in self.paths if p.resolve() == path)
            self.refresh_actions()
            await self.refresh_toolbar()
            self.area.focus()
            self.notify("Plugin gespeichert und neu geladen")

    def action_plugins_menu(self):
        self.push_screen(PluginMenu(self.plugins, self.paths, self.plugin), self.manage)

    async def manage(self, choice):
        if not choice:
            return
        self.plugin, operation = choice
        operations = {"load": self.plugins.load, "unload": self.plugins.unload,
                      "start": self.plugins.start, "stop": self.plugins.stop}
        try:
            operations[operation](self.plugin)
        except Exception as error:
            self.notify(str(error), severity="error", markup=False)
            return
        self.refresh_actions()
        await self.refresh_toolbar()
        self.area.focus()
        self.notify(f"{self.plugin.name} · {self.plugins.status(self.plugin)}", markup=False)

    async def action_reload(self):
        await self.manage((self.plugin, "load"))

    async def action_unload(self):
        if isinstance(self.screen, Panel):
            return
        await self.manage((self.plugin, "unload"))

    def action_save(self):
        if isinstance(self.screen, SourceEditor):
            self.screen.save_source()
            return
        if isinstance(self.screen, Panel):
            return
        if self.current.path is None:
            self.action_save_as()
        else:
            self.save_to(self.current.path)

    def action_save_as(self):
        self.push_screen(FileName(), self.save_to)

    def save_to(self, path):
        if not path:
            return
        try:
            if any(d.path == path and d is not self.current for d in self.docs.values()):
                raise ValueError("Datei bereits in einem anderen Tab geöffnet")
            self.current.save(path)
        except (OSError, ValueError) as error:
            self.notify(str(error), severity="error", markup=False)
            return
        self.confirm_text = None
        self.current.tab.label = Text(self.current.title)
        self.sub_title = str(path)
        self.notify("Gespeichert")
        if self.explorer.display:
            self.explorer.reload()
        self.area.focus()

    def action_files(self):
        self.menu("Datei", {"new": "Neu · Strg+N", "explorer": "Öffnen · Strg+O",
                            "save": "Speichern · Strg+S", "save_as": "Speichern unter …",
                            "close_tab": "Tab schließen", "close_editor": "Beenden · Strg+Q"})

    def menu(self, title, items):
        async def selected(op):
            if op in ("undo", "redo"):
                await self.area.run_action(op)
                self.area.focus()
            elif op:
                await self.run_action(op)

        self.push_screen(Choices(title, items), selected)

    def action_explorer(self):
        self.explorer.display = not self.explorer.display
        if self.explorer.display:
            self.explorer.reload()
            self.explorer.focus()
        else:
            self.area.focus()

    async def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected):
        await self.open_document(event.path)

    async def action_new(self):
        await self.open_document(None)

    async def open_document(self, path):
        try:
            if path:
                path = path.resolve()
                for doc in self.docs.values():
                    if doc.path == path:
                        self.activate_doc(doc)
                        return
            self.counter += 1
            doc = Document(self.counter, path)
        except (OSError, ValueError) as error:
            self.notify(str(error), severity="error", markup=False)
            return
        self.docs[doc.tab.id] = doc
        await self.query_one("#documents").mount(doc.area)
        await self.tabs.add_tab(doc.tab)
        self.activate_doc(doc)

    def activate_doc(self, doc):
        self.confirm_text = None
        self.current.area.display = False
        self.current = doc
        self.tabs.active = doc.tab.id
        self.area.display = True
        self.sub_title = str(doc.path or doc.title)
        self.output.display = False
        self.area.focus()

    def on_tabs_tab_activated(self, event: Tabs.TabActivated):
        if event.tab.id == self.tabs.active and event.tab.id in self.docs:
            self.activate_doc(self.docs[event.tab.id])

    def action_next_tab(self):
        docs = list(self.docs.values())
        self.activate_doc(docs[(docs.index(self.current) + 1) % len(docs)])

    def on_text_area_changed(self, event: TextArea.Changed):
        for doc in self.docs.values():
            if event.text_area is doc.area:
                doc.tab.label = Text(doc.title)
                self.confirm_text = None
                break

    async def action_close_tab(self):
        doc = self.current

        async def close(result):
            if result != "discard":
                return
            if len(self.docs) == 1:
                await self.action_new()
            del self.docs[doc.tab.id]
            self.activate_doc(next(iter(self.docs.values())))
            await self.tabs.remove_tab(doc.tab.id)
            await doc.area.remove()

        if doc.dirty:
            self.push_screen(Choices(f"{doc.title} verwerfen?",
                                     {"cancel": "Abbrechen", "discard": "Verwerfen"}), close)
        else:
            await close("discard")

    def action_close_editor(self):
        if isinstance(self.screen, Panel):
            self.screen.action_cancel()
            return
        dirty = [doc for doc in self.docs.values() if doc.dirty]
        if dirty and self.confirm_text is None:
            self.confirm_text = self.area.text
            self.notify(f"{len(dirty)} ungespeicherte Tabs. Erneut Strg+Q zum Verwerfen",
                        severity="warning")
            return
        self.exit()
