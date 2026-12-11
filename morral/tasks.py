"""The five tasks, with Sala's own prompts (comun.prompts), and the person's word list."""

from __future__ import annotations

from pathlib import Path

from comun.prompts import LANGUAGE_NAMES, Word, workshop_prompt

# (id, Spanish, English)
TASKS = [
    ("translate", "Traducir", "Translate"),
    ("plain", "Lenguaje sencillo", "Plain words"),
    ("letter", "Escribir una carta", "Write a letter"),
    ("summary", "Resumir", "Summarize"),
    ("ask", "Preguntar sobre un texto", "Ask about a text"),
]
TARGETS = ["es", "en", "pt", "fr"]
MAX_CHARS = 12000   # about 3,500 tokens of Spanish; with the reply it fits the 8K context

ASK_FROM_TEXT = (" Answer only from the text the user gives. Quote, between quotation marks, the sentence or "
                 "sentences you relied on. If the text does not answer the question, say so.")


def target_name(code: str) -> str:
    names = LANGUAGE_NAMES.get(code, {"es": code, "en": code})
    return f"{names['es']} / {names['en']}" if names["es"] != names["en"] else names["es"]


def read_words(path: Path) -> list[Word]:
    """palabras.txt: one word per line, 'term' to keep it as is or 'term = translation'. # starts a comment."""
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        term, _, translation = line.partition("=")
        if term.strip():
            out.append(Word(term.strip(), translation.strip()))
    return out


def messages(task: str, text: str, target: str = "es", question: str = "", words=()) -> tuple[str, str, bool]:
    """(system, user, cut): `cut` is True if the text was too long and was shortened."""
    cut = len(text) > MAX_CHARS
    text = text[:MAX_CHARS]
    if task == "ask":
        system = workshop_prompt("ask", question + "\n" + text, target, words)
        if text.strip():
            return system + ASK_FROM_TEXT, f"Text:\n{text}\n\nQuestion: {question}", cut
        return system, question, cut
    return workshop_prompt(task, text, target, words), text, cut
