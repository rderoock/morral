"""python3 -m morral [--root FOLDER] [--text] [--selftest]

FOLDER holds morral.json, engine/, models/ (a Morral stick, or Persistent/Morral).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path


def selftest(root: Path) -> int:
    """Load the model and run each task once on a short Spanish text; print what came out."""
    from . import place
    from .engine import Engine
    from .tasks import TASKS, messages
    engine = Engine(root, place.config(root), log=print)
    started = time.monotonic()
    engine.start()
    print(f"loaded in {time.monotonic() - started:.0f} s")
    text = ("La asamblea acordó que el lunes a las seis de la mañana se hará un bloqueo pacífico de la carretera "
            "para impedir que entren las máquinas de la minera. Lupe se encarga de avisar a la prensa.")
    try:
        for task, es, _ in TASKS:
            t = time.monotonic()
            system, user, _ = messages(task, text, "en", "¿Quién avisa a la prensa?")
            out = "".join(engine.chat(system, user, max_tokens=400))
            print(f"\n== {es} ({time.monotonic() - t:.0f} s)\n{out}")
            if not out.strip():
                print("EMPTY REPLY")
                return 1
    finally:
        engine.stop()
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(prog="morral")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--text", action="store_true", help="run in the terminal instead of a window")
    ap.add_argument("--selftest", action="store_true", help="load the model and try each task")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest(args.root))
    if not args.text:
        try:
            from .window import run
        except (ImportError, ValueError) as exc:
            print(f"No se pudo abrir la ventana ({exc}); se usa la terminal. / The window could not open.")
        else:
            run(args.root)
            return
    from .text import run
    run(args.root)


if __name__ == "__main__":
    main()
