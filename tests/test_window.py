"""The window, on a virtual display (xvfb-run). Skipped where GTK isn't installed."""
import os
import time

import pytest

try:
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import GLib, Gtk
except Exception as exc:  # no GTK here (or a broken binding): the window test can't run
    pytest.skip(f"GTK 3 not available: {exc}", allow_module_level=True)

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="needs a display (xvfb-run)")


def pump(until, timeout=30):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if until():
            return True
        time.sleep(0.05)
    return False


def shot(window, path):
    from gi.repository import Gdk
    gdk = window.get_window()
    pixbuf = Gdk.pixbuf_get_from_window(gdk, 0, 0, gdk.get_width(), gdk.get_height())
    pixbuf.savev(path, "png", [], [])


def test_window_loads_runs_a_task_and_shows_the_result(root, tmp_path, monkeypatch):
    monkeypatch.setenv("MORRAL_PERSISTENT", str(tmp_path / "no-persistent"))
    from morral.window import Window
    win = Window(root)
    win.connect("destroy", lambda *_: None)
    try:
        assert pump(lambda: win.go.get_sensitive()), win.status.get_text()
        assert "Listo" in win.status.get_text()
        assert win.target.get_visible() and not win.question.get_visible()
        win.input.get_buffer().set_text("La asamblea acordó un bloqueo el lunes.")
        win.go.clicked()
        assert pump(lambda: "ECO:" in win.text(win.output) and win.go.get_sensitive())
        assert win.text(win.output).startswith("ECO: La asamblea")
        assert "Revise" in win.status.get_text()
        if os.environ.get("MORRAL_SHOTS"):
            pump(lambda: False, timeout=1)
            shot(win, os.path.join(os.environ["MORRAL_SHOTS"], "window.png"))
        win.keep.clicked()
        assert pump(lambda: "desbloquee" in win.status.get_text())
    finally:
        win.engine.stop()
        win.destroy()
        GLib.idle_add(lambda: None)


def test_group_package_adds_words_and_documents(root, tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("MORRAL_PERSISTENT", str(tmp_path / "no-persistent"))
    from morral.group import Group
    from morral.window import Window
    win = Window(root)
    win.connect("destroy", lambda *_: None)
    try:
        assert not win.docs.get_visible()
        manifest = {"group": "Barrio", "made": "2026-12-12", "documents": [
            {"file": "documentos/a.md", "title": "Asamblea", "delete_after": "2027-03-01"}]}
        win.set_group(Group({"manifest.json": json.dumps(manifest).encode(), "palabras.txt": b"tequio\n",
                             "documentos/a.md": "# Asamblea\nAcuerdos.".encode()}))
        assert win.docs.get_visible() and win.words[0].term == "tequio"
        assert "Barrio" in win.status.get_text()
        win.docs.set_active_id("documentos/a.md")
        assert win.text(win.input).startswith("# Asamblea")
        if os.environ.get("MORRAL_SHOTS"):
            pump(lambda: False, timeout=1)
            shot(win, os.path.join(os.environ["MORRAL_SHOTS"], "window-package.png"))
    finally:
        win.engine.stop()
        win.destroy()
        GLib.idle_add(lambda: None)


def test_a_group_addon_loads_and_a_tick_switches_it_on(root, tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("MORRAL_PERSISTENT", str(tmp_path / "no-persistent"))
    config = json.loads((root / "morral.json").read_text())
    (root / "morral.json").write_text(json.dumps(config | {"base": "Qwen/Qwen3-4B"}))
    from morral.group import Group
    from morral.window import Window
    win = Window(root)
    win.connect("destroy", lambda *_: None)
    try:
        assert pump(lambda: win.go.get_sensitive()) and not win.use_addon.get_visible()
        manifest = {"group": "Barrio", "made": "2026-12-12", "documents": [], "addons": [
            {"file": "complementos/jmx_Latn-1.gguf", "language": "jmx_Latn", "id": "1", "base": "Qwen/Qwen3-4B", "into": "es"}]}
        win.set_group(Group({"manifest.json": json.dumps(manifest).encode(),
                             "complementos/jmx_Latn-1.gguf": b"GGUF-addon"}))
        assert pump(lambda: win.addon is not None and win.go.get_sensitive()), win.status.get_text()
        assert win.use_addon.get_visible() and "jmx_Latn" in [row[1] for row in win.target.get_model()]

        def translate(target="es"):
            win.target.set_active_id(target)
            win.input.get_buffer().set_text("ñuu savi")
            win.go.clicked()
            assert pump(lambda: "ECO:" in win.text(win.output) and win.go.get_sensitive())
            return win.text(win.output)

        assert "ADDON 0" in translate()                       # ticked: on
        win.use_addon.set_active(False)
        assert "ADDON" not in translate()                     # unticked: off
        assert "ADDON 0" in translate("jmx_Latn")             # into the group's language: always on
        win.task = "summary"
        win.input.get_buffer().set_text("ñuu savi")
        win.use_addon.set_active(True)
        win.go.clicked()
        assert pump(lambda: "ECO:" in win.text(win.output) and win.go.get_sensitive())
        assert "ADDON" not in win.text(win.output)            # other tasks never use it
        if os.environ.get("MORRAL_SHOTS"):
            win.on_task(None, "translate")
            pump(lambda: False, timeout=1)
            shot(win, os.path.join(os.environ["MORRAL_SHOTS"], "window-addon.png"))
    finally:
        win.engine.stop()
        win.destroy()
        GLib.idle_add(lambda: None)


def test_an_addon_for_another_model_is_not_loaded(root, tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("MORRAL_PERSISTENT", str(tmp_path / "no-persistent"))
    config = json.loads((root / "morral.json").read_text())
    (root / "morral.json").write_text(json.dumps(config | {"base": "mistralai/Ministral-3-3B"}))
    from morral.group import Group
    from morral.window import Window
    win = Window(root)
    win.connect("destroy", lambda *_: None)
    try:
        assert pump(lambda: win.go.get_sensitive())
        manifest = {"group": "Barrio", "made": "2026-12-12", "documents": [], "addons": [
            {"file": "complementos/jmx_Latn-1.gguf", "language": "jmx_Latn", "id": "1", "base": "Qwen/Qwen3-4B", "into": "es"}]}
        win.set_group(Group({"manifest.json": json.dumps(manifest).encode(), "complementos/jmx_Latn-1.gguf": b"GGUF"}))
        assert win.addon is None and not win.use_addon.get_visible()
        assert "otro modelo de texto" in win.status.get_text()
    finally:
        win.engine.stop()
        win.destroy()
        GLib.idle_add(lambda: None)


def test_an_addon_that_crashes_the_engine_leaves_morral_working_without_it(root, tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("MORRAL_PERSISTENT", str(tmp_path / "no-persistent"))
    config = json.loads((root / "morral.json").read_text())
    (root / "morral.json").write_text(json.dumps(config | {"base": "Qwen/Qwen3-4B"}))
    from morral.group import Group
    from morral.window import Window
    win = Window(root)
    win.connect("destroy", lambda *_: None)
    try:
        assert pump(lambda: win.go.get_sensitive())
        manifest = {"group": "Barrio", "made": "2026-12-12", "documents": [], "addons": [
            {"file": "complementos/jmx_Latn-1.gguf", "language": "jmx_Latn", "id": "1", "base": "Qwen/Qwen3-4B", "into": "es"}]}
        win.set_group(Group({"manifest.json": json.dumps(manifest).encode(), "complementos/jmx_Latn-1.gguf": b"GGUF-CRASH"}))
        assert pump(lambda: "No se pudo cargar" in win.status.get_text() and win.go.get_sensitive()), win.status.get_text()
        assert win.addon is None and not win.use_addon.get_visible()
        win.input.get_buffer().set_text("hola")
        win.go.clicked()
        assert pump(lambda: "ECO:" in win.text(win.output) and win.go.get_sensitive())
    finally:
        win.engine.stop()
        win.destroy()
        GLib.idle_add(lambda: None)
