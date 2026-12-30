import re
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

from .storage import replace_checked

Action = Callable[[str], str]


class ActionRegistry:
    def __init__(self):
        self.windows: dict[str, str] = {}
        self.dialogs: dict[str, str] = {}
        self.menus: dict[str, dict[str, str]] = {}
        self.buttons: dict[str, str] = {}
        self._actions: dict[str, Action] = {}

    def __iter__(self):
        return iter(self._actions)

    def register(self, name: str, action: Action, *, button: str | None = None,
                 window: str | None = None, dialog: str | None = None):
        if not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", name):
            raise ValueError(f"Ungültige Aktions-ID: {name}")
        if name in self._actions:
            raise ValueError(f"Aktion bereits registriert: {name}")
        if not callable(action):
            raise TypeError(f"{name} ist nicht aufrufbar")
        labels = ((button, self.buttons), (window, self.windows), (dialog, self.dialogs))
        for label, _ in labels:
            if label is not None and (not isinstance(label, str) or not label.strip()):
                raise ValueError("Leere Beschriftung")
        for label, mapping in labels:
            if label:
                mapping[name] = label
        self._actions[name] = action

    def add_menu_item(self, owner: str, label: str, target: str):
        """Both actions must be registered by this plugin before linking them."""
        if owner not in self or target not in self:
            raise ValueError("Menü verweist auf eine unbekannte Aktion")
        items = self.menus.setdefault(owner, {})
        if not isinstance(label, str) or not label.strip() or label in items:
            raise ValueError("Menüeintrag leer oder doppelt")
        items[label] = target

    def execute(self, name: str, text: str) -> str:
        if name not in self._actions:
            raise ValueError(f"Unbekannte Aktion: {name}")
        result = self._actions[name](text)
        if not isinstance(result, str):
            raise TypeError(f"{name} muss Text zurückgeben")
        return result


class PluginManager:
    """A stopped plugin keeps its callbacks, an unloaded one releases them."""

    def __init__(self, actions: ActionRegistry):
        self.actions = actions
        self._loaded: dict[Path, ActionRegistry] = {}
        self._active: set[Path] = set()

    def status(self, path: Path) -> str:
        path = path.resolve()
        if path in self._active:
            return "aktiv"
        return "gestoppt" if path in self._loaded else "entladen"

    def source(self, name: str) -> Path | None:
        return next((p for p in self._active if name in self._loaded[p]), None)

    def load(self, path: Path):
        """Read fresh source and validate all registrations before replacing any."""
        path = path.resolve()
        self._install(path, self._prepare(path, path.read_bytes()))

    def save_source(self, path: Path, original: bytes, text: str, bound=()):
        path = path.resolve()
        updated = text.encode("utf-8")
        staged = self._prepare(path, updated)
        removed = set(self._loaded[path]) - set(staged)
        if removed.intersection(bound):
            raise ValueError("Vor dem Entfernen einer Aktion bitte ihr Kürzel löschen.")
        replace_checked(path, original, updated)
        self._install(path, staged)

    def _prepare(self, path: Path, source: bytes) -> ActionRegistry:
        module = ModuleType(path.stem)
        module.__file__ = str(path)
        exec(compile(source, str(path), "exec"), module.__dict__)
        staged = ActionRegistry()
        module.activate(staged)
        if not staged._actions:
            raise ValueError("Plugin registriert keine Aktionen")
        self._validate(path, staged)
        return staged

    def _validate(self, path: Path, staged: ActionRegistry):
        conflicts = [name for name in staged
                     if name in self.actions and self.source(name) != path]
        if conflicts:
            raise ValueError(f"Aktionskonflikt: {', '.join(conflicts)}")

    def _install(self, path: Path, staged: ActionRegistry):
        self._validate(path, staged)
        self.stop(path)
        # Keep a snapshot independent of the registry passed to plugin code.
        snapshot = ActionRegistry()
        snapshot._actions.update(staged._actions)
        snapshot.windows.update(staged.windows)
        snapshot.dialogs.update(staged.dialogs)
        self.actions.windows.update(snapshot.windows)
        self.actions.dialogs.update(snapshot.dialogs)
        snapshot.buttons.update(staged.buttons)
        snapshot.menus = {k: v.copy() for k, v in staged.menus.items()}
        self.actions.menus.update(snapshot.menus)
        self._loaded[path] = snapshot
        self.actions._actions.update(snapshot._actions)
        self.actions.buttons.update(snapshot.buttons)
        self._active.add(path)

    def start(self, path: Path):
        path = path.resolve()
        if path not in self._loaded:
            self.load(path)
        elif path not in self._active:
            self._install(path, self._loaded[path])

    def stop(self, path: Path):
        path = path.resolve()
        if path in self._active:
            for name in self._loaded[path]:
                del self.actions._actions[name]
                self.actions.windows.pop(name, None)
                self.actions.dialogs.pop(name, None)
                self.actions.buttons.pop(name, None)
                self.actions.menus.pop(name, None)
            self._active.remove(path)

    def unload(self, path: Path):
        self.stop(path)
        self._loaded.pop(path.resolve(), None)
