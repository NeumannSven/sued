import argparse
import sys
from pathlib import Path

from .core import ActionRegistry, PluginManager


def main():
    parser = argparse.ArgumentParser(prog="sued", description="SUED · Super Editor")
    parser.add_argument("--plugin", type=Path, default=Path(__file__).with_name("example.py"),
                        help="Vertrauenswürdige Python-Datei statt Beispielplugin")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("actions", help="Aktions-IDs auflisten")
    action = commands.add_parser("action", help="Text transformieren")
    action.add_argument("name")
    action.add_argument("text", nargs="?", help="Ohne Text wird stdin gelesen")
    edit = commands.add_parser("edit", help="UTF-8-Datei bearbeiten")
    edit.add_argument("file", type=Path)

    args = parser.parse_args()
    actions = ActionRegistry()
    actions.register("text.upper", str.upper)
    actions.register("text.lower", str.lower)
    plugins = PluginManager(actions)
    try:
        plugins.load(args.plugin)
        if args.command == "actions":
            print(*actions, sep="\n")
        elif args.command == "action":
            text = args.text if args.text is not None else sys.stdin.read()
            sys.stdout.write(actions.execute(args.name, text))
        else:
            from .ui import Editor
            Editor(plugins, args.plugin, getattr(args, "file", None)).run()
    except Exception as error:
        parser.error(str(error))
