import argparse
import sys
from pathlib import Path

from .core import ActionRegistry, PluginManager


def main():
    parser = argparse.ArgumentParser(prog="sued", description="SUED · Super Editor")
    parser.add_argument("--plugin", type=Path, action="append",
                        help="Vertrauenswürdige Python-Datei (mehrfach möglich)")
    parser.add_argument("--keymap", type=Path, help="TOML-Datei mit Tastenkürzeln")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("actions", help="Aktions-IDs auflisten")
    action = commands.add_parser("action", help="Text transformieren")
    action.add_argument("name")
    action.add_argument("text", nargs="?", help="Ohne Text wird stdin gelesen")
    edit = commands.add_parser("edit", help="UTF-8-Datei bearbeiten")
    edit.add_argument("file", type=Path)
    edit.add_argument("more", type=Path, nargs="*", help="Weitere Dateien in Tabs")

    args = parser.parse_args()
    actions = ActionRegistry()
    actions.register("text.upper", str.upper)
    actions.register("text.lower", str.lower)
    plugins = PluginManager(actions)
    try:
        paths = args.plugin or [Path(__file__).with_name("example.py")]
        for path in paths:
            plugins.load(path)
        if args.command == "actions":
            print(*actions, sep="\n")
        elif args.command == "action":
            text = args.text if args.text is not None else sys.stdin.read()
            sys.stdout.write(actions.execute(args.name, text))
        else:
            from .ui import Editor
            from .keymap import read_keymap
            Editor(plugins, paths, getattr(args, "file", None),
                   keymap=read_keymap(args.keymap, actions), keymap_path=args.keymap,
                   extra_files=tuple(getattr(args, "more", ()))).run()
    except Exception as error:
        parser.error(str(error))
