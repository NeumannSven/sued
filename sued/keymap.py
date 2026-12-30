import re
import tomllib
from pathlib import Path

from .core import ActionRegistry


def read_keymap(path: Path | None, actions: ActionRegistry) -> dict[str, str]:
    if path is None:
        return {}
    with path.open("rb") as stream:
        entries = tomllib.load(stream).get("keymap")
    if not isinstance(entries, dict):
        raise ValueError("Tabelle [keymap] fehlt")
    return validate(entries, actions)


def validate(entries, actions):
    result = {}
    for raw, name in entries.items():
        key = raw.strip().lower()
        if not re.fullmatch(r"f(?:[1-9]|1[0-2])|ctrl\+[a-z]", key):
            raise ValueError(f"Unbekanntes Kürzel: {raw}")
        if key in result or key in {
            "f2", "f3", "f4", "f5", "f6", "f7", "ctrl+n", "ctrl+o", "ctrl+t", "ctrl+s", "ctrl+q", "ctrl+p",
            "ctrl+c", "ctrl+i", "ctrl+m", "ctrl+j", "ctrl+h",
            "ctrl+a", "ctrl+e", "ctrl+w", "ctrl+d", "ctrl+x", "ctrl+v",
            "ctrl+u", "ctrl+k", "ctrl+z", "ctrl+y",
        }:
            raise ValueError(f"Kürzel belegt: {raw}")
        if name not in actions:
            raise ValueError(f"Unbekannte Aktion: {name}")
        result[key] = name
    return result


def assign(path: Path | None, current: dict[str, str], name: str, raw: str):
    """Replace all shortcuts of one action, preserving other TOML content."""
    result = {k: v for k, v in current.items() if v != name}
    if raw.strip():
        key = next(iter(validate({raw: name}, [name])))
        if key in result:
            raise ValueError(f"{key} ist mit {result[key]} belegt")
        result[key] = name
    if path:
        import tomlkit
        from .storage import replace_checked

        original = path.read_bytes()
        doc = tomlkit.parse(original.decode("utf-8"))
        entries = doc["keymap"]
        if validate(entries, current.values()) != current:
            raise ValueError("Tastenbelegung extern geändert. Bitte neu starten.")
        for old in list(entries):
            if entries[old] == name:
                del entries[old]
        if raw.strip():
            entries[key] = name
        replace_checked(path, original, tomlkit.dumps(doc).encode("utf-8"))
    return result
