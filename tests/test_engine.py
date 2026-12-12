import os
import subprocess
import sys

from morral import place
from morral.engine import Engine
from morral.tasks import messages, read_words


def test_engine_starts_streams_and_stops(root):
    engine = Engine(root, place.config(root))
    engine.start(timeout=30)
    try:
        system, user, cut = messages("summary", "La asamblea acordó un bloqueo el lunes.", "es")
        out = "".join(engine.chat(system, user))
        assert out.startswith("ECO: La asamblea acordó")     # Qwen's empty think block is gone
        assert "Summarize" in out and not cut
    finally:
        pid = engine.proc.pid
        engine.stop()
    assert engine.proc is None
    try:
        os.kill(pid, 0)
        alive = True
    except ProcessLookupError:
        alive = False
    assert not alive


def test_a_noexec_stick_runs_from_a_copy_in_memory(root, monkeypatch):
    monkeypatch.setattr("morral.engine.noexec", lambda path: True)
    engine = Engine(root, place.config(root))
    engine.start(timeout=30)
    try:
        assert engine._ram_copy and engine._ram_copy.exists()
        copy = engine._ram_copy
    finally:
        engine.stop()
    assert not copy.exists()


def test_missing_files_are_named_plainly(root):
    (root / "models" / "model.gguf").unlink()
    assert "Falta el modelo model.gguf" in Engine(root, place.config(root)).check()[0]


def test_ask_answers_from_the_text_and_quotes_it(root):
    system, user, _ = messages("ask", "El bloqueo es el lunes.", "es", "¿Cuándo es el bloqueo?")
    assert "Quote" in system and user.startswith("Text:\nEl bloqueo") and user.endswith("¿Cuándo es el bloqueo?")
    system, user, _ = messages("ask", "", "es", "¿Qué es un amparo?")
    assert "Quote" not in system and user == "¿Qué es un amparo?"


def test_long_texts_are_cut_and_the_person_is_told():
    _, user, cut = messages("plain", "a" * 20000)
    assert cut and len(user) == 12000


def test_word_list_keeps_and_translates_terms(tmp_path):
    words = tmp_path / "palabras.txt"
    words.write_text("# las palabras del grupo\ntequio\nasamblea = assembly\n\n", encoding="utf-8")
    found = read_words(words)
    assert [(w.term, w.translation) for w in found] == [("tequio", ""), ("asamblea", "assembly")]
    system, _, _ = messages("translate", "El tequio de la asamblea.", "en", words=found)
    assert "tequio" in system and "asamblea -> assembly" in system


def test_the_terminal_version_works_without_a_window(root):
    feed = "2\nLa asamblea acordó un bloqueo el lunes.\nFIN\n\n"
    done = subprocess.run([sys.executable, str(root / "app" / "run.py"), "--root", str(root), "--text"],
                          input=feed, capture_output=True, text=True, timeout=60)
    assert "ECO: La asamblea acordó" in done.stdout, done.stdout + done.stderr
    assert not list(root.rglob("__pycache__"))            # nothing written to the stick


def test_addons_load_switched_off_and_a_request_switches_one_on(root):
    engine = Engine(root, place.config(root))
    assert engine.base is None
    engine.start(timeout=30, addons={"complementos/jmx_Latn-x.gguf": b"GGUF-addon"})
    try:
        [path] = engine.addons
        assert path.read_bytes() == b"GGUF-addon"
        assert oct(path.stat().st_mode & 0o777) == "0o600" and oct(path.parent.stat().st_mode & 0o777) == "0o700"
        system, user, _ = messages("translate", "ñuu savi", "es")
        assert "ADDON" not in "".join(engine.chat(system, user))                  # off unless a request says so
        assert "ADDON 0" in "".join(engine.chat(system, user, addon=0))
        assert "ADDON" not in "".join(engine.chat(system, user, addon=3))         # no such add-on: ignored
    finally:
        folder = path.parent
        engine.stop()
    assert not folder.exists() and engine.addons == []
