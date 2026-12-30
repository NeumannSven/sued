def greet(text: str) -> str:
    return f"Hallo, {text or 'Welt'}!"


def activate(actions):
    actions.register("example.hello", greet, button="Begrüßen")
    actions.register("example.shout", lambda text: greet(text).upper())
    actions.add_menu_item("example.hello", "Laut begrüßen", "example.shout")
    actions.register("example.stats", statistics, window="Textstatistik")
    actions.register("example.trim", str.strip, dialog="Leerraum an beiden Enden entfernen?")


def statistics(text: str) -> str:
    return f"{len(text)} Zeichen · {len(text.split())} Wörter"
