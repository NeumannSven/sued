def greet(text: str) -> str:
    return f"Hallo, {text or 'Welt'}!"


def activate(actions):
    actions.register("example.hello", greet)
