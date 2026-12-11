"""Morral in a terminal, for when the window can't open."""

from __future__ import annotations

from pathlib import Path

from . import place
from .engine import Engine, EngineError
from .tasks import TASKS, messages, read_words


def ask(prompt: str) -> str:
    try:
        return input(prompt)
    except EOFError:
        return ""


def read_text() -> str:
    print("Pegue el texto y termine con una línea que diga FIN. / Paste the text, then a line saying FIN.")
    lines = []
    while (line := ask("")) != "FIN":
        if line == "" and not lines:
            continue
        lines.append(line)
    return "\n".join(lines)


def run(root: Path) -> None:
    engine = Engine(root, place.config(root))
    words = read_words(root / "palabras.txt")
    print("Cargando el modelo… / Loading the model…")
    try:
        engine.start()
    except EngineError as exc:
        print(exc)
        return
    try:
        while True:
            print()
            for i, (_, es, en) in enumerate(TASKS, 1):
                print(f"  {i}. {es} / {en}")
            choice = ask("Elija un número, o Enter para salir / Pick a number, or Enter to quit: ").strip()
            if not choice.isdigit() or not 1 <= int(choice) <= len(TASKS):
                break
            task = TASKS[int(choice) - 1][0]
            target = ask("¿A qué idioma? (es, en) / Into? ").strip() or "es" if task == "translate" else "es"
            question = ask("Pregunta / Question: ").strip() if task == "ask" else ""
            system, user, cut = messages(task, read_text(), target, question, words)
            if cut:
                print("(Texto muy largo: se usa solo el principio. / Only the beginning is used.)")
            print()
            for piece in engine.chat(system, user):
                print(piece, end="", flush=True)
            print("\n\n(Revise el resultado antes de usarlo. / Check the result before you use it.)")
    except KeyboardInterrupt:
        pass
    finally:
        engine.stop()
