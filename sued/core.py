import re
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

Action = Callable[[str], str]


class ActionRegistry:
    def __init__(self):
        self._actions: dict[str, Action] = {}

    def __iter__(self):
        return iter(self._actions)

    def register(self, name: str, action: Action):
        if not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", name):
            raise ValueError(f"Ungültige Aktions-ID: {name}")
        if name in self._actions:
            raise ValueError(f"Aktion bereits registriert: {name}")
        if not callable(action):
            raise TypeError(f"{name} ist nicht aufrufbar")
        self._actions[name] = action

    def execute(self, name: str, text: str) -> str:
        if name not in self._actions:
            raise ValueError(f"Unbekannte Aktion: {name}")
        result = self._actions[name](text)
        if not isinstance(result, str):
            raise TypeError(f"{name} muss Text zurückgeben")
        return result


class PluginManager:
    def __init__(self, actions: ActionRegistry):
        self.actions = actions
        self._plugins: dict[Path, tuple[str, ...]] = {}

    def load(self, path: Path):
        """Stage registrations separately so failed reloads preserve live actions."""
        path = path.resolve()
        module = ModuleType(path.stem)
        module.__file__ = str(path)
        # Read fresh source even for same-size edits within one second.
        exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
        staged = ActionRegistry()
        module.activate(staged)
        names = tuple(staged)
        if not names:
            raise ValueError("Plugin registriert keine Aktionen")
        old = self._plugins.get(path, ())
        remaining = {k: v for k, v in self.actions._actions.items() if k not in old}
        conflicts = remaining.keys() & staged._actions.keys()
        if conflicts:
            raise ValueError(f"Aktionskonflikt: {', '.join(sorted(conflicts))}")
        self.actions._actions = remaining | staged._actions
        self._plugins[path] = names

    def unload(self, path: Path):
        for name in self._plugins.pop(path.resolve(), ()):
            del self.actions._actions[name]
