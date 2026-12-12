"""The Morral window (GTK 3, which Tails ships)."""

from __future__ import annotations

import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from . import group as groups  # noqa: E402
from . import place  # noqa: E402
from .engine import Engine, EngineError  # noqa: E402
from .tasks import TARGETS, TASKS, messages, read_words, target_name  # noqa: E402

WARNING = ("Todo se queda en esta computadora. El modelo puede equivocarse o suavizar lo que dice un texto: "
           "revise siempre el resultado.\n<span alpha='70%'>Everything stays on this computer. The model can be "
           "wrong or soften what a text says: always check the result.</span>")


def both(es: str, en: str) -> str:
    return f"{GLib.markup_escape_text(es)} <span alpha='65%'>/ {GLib.markup_escape_text(en)}</span>"


def label(es: str, en: str, **kw) -> Gtk.Label:
    lab = Gtk.Label(xalign=0, **kw)
    lab.set_markup(both(es, en))
    return lab


def button(es: str, en: str) -> Gtk.Button:
    b = Gtk.Button()
    b.add(label(es, en))
    return b


def text_area(editable: bool) -> tuple[Gtk.ScrolledWindow, Gtk.TextView]:
    view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, editable=editable, cursor_visible=editable,
                        left_margin=10, right_margin=10, top_margin=8, bottom_margin=8)
    scroll = Gtk.ScrolledWindow(hexpand=True, vexpand=True)
    scroll.add(view)
    return scroll, view


class Window(Gtk.Window):
    def __init__(self, root: Path, engine: Engine | None = None):
        super().__init__(title="Morral Común")
        self.root = root
        self.engine = engine or Engine(root, place.config(root))
        self.stick_words = read_words(root / "palabras.txt")
        self.words = list(self.stick_words)
        self.group = None
        self.addon: dict | None = None        # the group's translation add-on, once loaded into the model
        self.engine_lock = threading.Lock()   # the model starts, and restarts with an add-on, one at a time
        self.task = "translate"
        self.stopping = False
        self.set_default_size(1000, 680)
        self.connect("destroy", self.on_close)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=14)
        self.add(box)
        warn = Gtk.Label(xalign=0, wrap=True)
        warn.set_markup(WARNING)
        box.pack_start(warn, False, False, 0)

        tasks = Gtk.Box(spacing=6)
        first = None
        for tid, es, en in TASKS:
            r = Gtk.RadioButton.new_from_widget(first)
            r.add(label(es, en))
            r.set_mode(False)
            r.connect("toggled", self.on_task, tid)
            tasks.pack_start(r, False, False, 0)
            first = first or r
        box.pack_start(tasks, False, False, 0)

        self.options = Gtk.Box(spacing=8)
        self.target_label = label("Traducir al", "Into")
        self.target = Gtk.ComboBoxText()
        for code in TARGETS:
            self.target.append(code, target_name(code))
        self.target.set_active_id("en")
        self.use_addon = Gtk.CheckButton()
        self.question = Gtk.Entry(hexpand=True, placeholder_text="Su pregunta / Your question")
        self.options.pack_start(self.target_label, False, False, 0)
        self.options.pack_start(self.target, False, False, 0)
        self.options.pack_start(self.use_addon, False, False, 0)
        self.options.pack_start(self.question, True, True, 0)
        box.pack_start(self.options, False, False, 0)

        panes = Gtk.Box(spacing=12, homogeneous=True)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        top = Gtk.Box(spacing=6)
        top.pack_start(label("Texto", "Text"), False, False, 0)
        opener = button("Abrir archivo…", "Open file…")
        opener.connect("clicked", self.on_open)
        top.pack_end(opener, False, False, 0)
        pack = button("Paquete del grupo…", "Group package…")
        pack.connect("clicked", self.on_package)
        top.pack_end(pack, False, False, 0)
        self.docs = Gtk.ComboBoxText()
        self.docs.connect("changed", self.on_document)
        top.pack_end(self.docs, False, False, 0)
        left.pack_start(top, False, False, 0)
        scroll, self.input = text_area(True)
        left.pack_start(scroll, True, True, 0)
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        top = Gtk.Box(spacing=6)
        top.pack_start(label("Resultado", "Result"), False, False, 0)
        self.save = button("Guardar…", "Save…")
        self.save.connect("clicked", self.on_save)
        self.copy = button("Copiar", "Copy")
        self.copy.connect("clicked", self.on_copy)
        top.pack_end(self.save, False, False, 0)
        top.pack_end(self.copy, False, False, 0)
        right.pack_start(top, False, False, 0)
        scroll, self.output = text_area(False)
        right.pack_start(scroll, True, True, 0)
        panes.pack_start(left, True, True, 0)
        panes.pack_start(right, True, True, 0)
        box.pack_start(panes, True, True, 0)

        actions = Gtk.Box(spacing=8)
        self.go = button("Hacer", "Go")
        self.go.get_style_context().add_class("suggested-action")
        self.go.connect("clicked", self.on_go)
        self.halt = button("Parar", "Stop")
        self.halt.connect("clicked", lambda *_: setattr(self, "stopping", True))
        for b in (self.go, self.halt):
            actions.pack_start(b, False, False, 0)
        self.keep = button("Guardar Morral en mi Tails", "Keep Morral in my Tails")
        self.keep.connect("clicked", self.on_keep)
        actions.pack_end(self.keep, False, False, 0)
        box.pack_start(actions, False, False, 0)

        self.status = Gtk.Label(xalign=0, wrap=True)
        box.pack_start(self.status, False, False, 0)

        self.show_all()
        self.keep.set_visible(not place.running_installed(root))
        self.docs.set_visible(False)
        self.use_addon.set_no_show_all(True)
        self.on_task(first, "translate")
        self.busy(True)
        self.say("Cargando el modelo. Puede tardar uno o dos minutos.", "Loading the model. It can take a minute or two.")
        if self.engine.low_memory():
            self.say("Esta computadora tiene poca memoria libre; el modelo puede no cargar.",
                     "This computer has little free memory; the model may not load.")
        threading.Thread(target=self.load, daemon=True).start()
        try:
            kept, gone = groups.load_kept(root)
        except Exception as exc:  # a damaged copy: say so, don't stop Morral
            kept, gone = None, []
            self.say(f"No se pudo leer el paquete guardado / Could not read the kept package: {exc}")
        if kept:
            self.set_group(kept)
        if gone:
            self.say(f"Se borraron {len(gone)} actas que llegaron a su fecha de borrado.",
                     f"{len(gone)} minutes reached their deletion date and were deleted.")

    # -- helpers -----------------------------------------------------------------

    def say(self, es: str, en: str = "") -> None:
        self.status.set_markup(both(es, en) if en else GLib.markup_escape_text(es))

    def busy(self, on: bool, running: bool = False) -> None:
        self.go.set_sensitive(not on)
        self.halt.set_visible(running)

    def text(self, view: Gtk.TextView) -> str:
        buf = view.get_buffer()
        return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)

    # -- events --------------------------------------------------------------------

    def load(self) -> None:
        with self.engine_lock:
            try:
                self.engine.start()
            except EngineError as exc:
                GLib.idle_add(self.say, str(exc))
                return
        GLib.idle_add(self.say, "Listo.", "Ready.")
        GLib.idle_add(self.busy, False)

    def load_addon(self, entry: dict, data: bytes) -> None:
        """The add-on is loaded when the model starts, so the model starts again with it, switched off."""
        GLib.idle_add(self.busy, True)
        GLib.idle_add(self.say, "Cargando el complemento de traducción del grupo…", "Loading the group's translation add-on…")
        with self.engine_lock:
            try:
                self.engine.stop()
                self.engine.start(addons={entry["file"]: data})
            except EngineError as exc:
                GLib.idle_add(self.say, f"No se pudo cargar el complemento / Could not load the add-on: {exc}")
                try:
                    self.engine.stop()
                    self.engine.start()
                except EngineError as again:
                    GLib.idle_add(self.say, str(again))
                    return
                GLib.idle_add(self.busy, False)
                return
        GLib.idle_add(self.addon_ready, entry)
        GLib.idle_add(self.busy, False)

    def addon_ready(self, entry: dict) -> None:
        code = entry["language"]
        self.addon = entry
        name = target_name(code)
        if self.target.get_model() is not None and code not in [row[1] for row in self.target.get_model()]:
            self.target.append(code, name)
        self.use_addon.set_label("Complemento del grupo / Group add-on")
        self.use_addon.set_active(True)
        self.on_task(None, self.task)
        self.say(f"Complemento de traducción listo: {name}. Si el texto o la traducción está en esa lengua, déjelo marcado.",
                 f"Translation add-on ready: {name}. If the text or the translation is in that language, leave it ticked.")

    def on_task(self, widget, tid: str) -> None:
        if widget is not None and not widget.get_active():
            return
        self.task = tid
        self.target_label.set_visible(tid == "translate")
        self.target.set_visible(tid == "translate")
        self.question.set_visible(tid == "ask")
        self.use_addon.set_visible(tid == "translate" and self.addon is not None)

    def on_go(self, *_) -> None:
        text, question = self.text(self.input).strip(), self.question.get_text().strip()
        if self.task == "ask" and not question:
            self.say("Escriba su pregunta.", "Write your question.")
            return
        if self.task != "ask" and not text:
            self.say("Pegue o abra un texto primero.", "Paste or open a text first.")
            return
        target = self.target.get_active_id() or "en"
        system, user, cut = messages(self.task, text, target, question, self.words)
        use = (0 if self.task == "translate" and self.addon is not None
               and (self.use_addon.get_active() or target == self.addon["language"]) else None)
        self.output.get_buffer().set_text("")
        self.stopping = False
        self.busy(True, running=True)
        self.say("Escribiendo…" + (" (Texto muy largo: se usa solo el principio.)" if cut else ""),
                 "Writing…" + (" (Very long text: only the beginning is used.)" if cut else ""))
        threading.Thread(target=self.run, args=(system, user, use), daemon=True).start()

    def run(self, system: str, user: str, addon: int | None = None) -> None:
        try:
            for piece in self.engine.chat(system, user, stop=lambda: self.stopping, addon=addon):
                GLib.idle_add(self.append, piece)
            GLib.idle_add(self.say, "Listo. Revise el resultado antes de usarlo.",
                          "Done. Check the result before you use it.")
        except Exception as exc:  # the engine died or the connection broke
            GLib.idle_add(self.say, f"Algo falló / Something failed: {exc}")
        GLib.idle_add(self.busy, False)

    def append(self, piece: str) -> None:
        buf = self.output.get_buffer()
        buf.insert(buf.get_end_iter(), piece)

    def on_open(self, *_) -> None:
        dialog = Gtk.FileChooserDialog(title="Abrir / Open", parent=self, action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Abrir", Gtk.ResponseType.OK)
        plain = Gtk.FileFilter()
        plain.set_name("Texto / Text (.txt, .md)")
        plain.add_mime_type("text/plain")
        plain.add_pattern("*.md")
        dialog.add_filter(plain)
        if dialog.run() == Gtk.ResponseType.OK:
            try:
                self.input.get_buffer().set_text(Path(dialog.get_filename()).read_text(encoding="utf-8",
                                                                                     errors="replace"))
            except OSError as exc:
                self.say(str(exc))
        dialog.destroy()

    def set_group(self, group) -> None:
        self.group = group
        own = {w.term.casefold() for w in group.words}
        self.words = group.words + [w for w in self.stick_words if w.term.casefold() not in own]
        self.docs.remove_all()
        self.docs.append("", "Documentos del grupo / Group documents")
        for doc in group.documents:
            self.docs.append(doc["file"], doc["title"] + (f"  ({doc['delete_after']})" if doc.get("delete_after") else ""))
        self.docs.set_active_id("")
        self.docs.set_visible(bool(group.documents))
        self.say(*group.summary())
        fits = group.addons_for(self.engine.base)
        if fits and self.addon is None:
            entry = fits[0]
            threading.Thread(target=self.load_addon, args=(entry, group.files[entry["file"]]), daemon=True).start()
        elif group.manifest.get("addons") and not fits:
            self.status_add("El paquete trae un complemento de traducción, pero es para otro modelo de texto que el de este Morral.",
                            "The package has a translation add-on, but for a different text model than this Morral's.")

    def on_document(self, *_) -> None:
        path = self.docs.get_active_id()
        if self.group and path:
            self.input.get_buffer().set_text(self.group.text(path))

    def on_package(self, *_) -> None:
        dialog = Gtk.FileChooserDialog(title="Paquete del grupo / Group package", parent=self,
                                       action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Abrir", Gtk.ResponseType.OK)
        only = Gtk.FileFilter()
        only.set_name("Paquete de Común (.comun)")
        only.add_pattern("*.comun")
        dialog.add_filter(only)
        path = dialog.get_filename() if dialog.run() == Gtk.ResponseType.OK else None
        dialog.destroy()
        if not path:
            return
        ask = Gtk.Dialog(title="Clave / Passphrase", transient_for=self, modal=True)
        ask.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Abrir", Gtk.ResponseType.OK)
        ask.set_default_response(Gtk.ResponseType.OK)
        area = ask.get_content_area()
        area.set_spacing(8)
        area.set_border_width(12)
        area.add(label("La clave que mostró Sala al hacer el paquete", "The passphrase Sala showed when it made the package"))
        entry = Gtk.Entry(visibility=False, activates_default=True, width_chars=40)
        area.add(entry)
        ask.show_all()
        secret = entry.get_text() if ask.run() == Gtk.ResponseType.OK else ""
        ask.destroy()
        if not secret:
            return
        self.say("Abriendo el paquete…", "Opening the package…")

        def work():
            try:
                group, kept = groups.open_package(self.root, Path(path), secret)
            except Exception as exc:
                GLib.idle_add(self.say, str(exc))
                return
            GLib.idle_add(self.set_group, group)
            if not kept:
                GLib.idle_add(self.status_add, "Solo por esta sesión: Morral no está guardado en su Tails.",
                              "For this session only: Morral is not kept in your Tails.")
        threading.Thread(target=work, daemon=True).start()

    def status_add(self, es: str, en: str) -> None:
        self.status.set_markup(self.status.get_label() + "\n" + both(es, en))

    def on_copy(self, *_) -> None:
        from gi.repository import Gdk
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(self.text(self.output), -1)
        self.say("Copiado.", "Copied.")

    def on_save(self, *_) -> None:
        dialog = Gtk.FileChooserDialog(title="Guardar / Save", parent=self, action=Gtk.FileChooserAction.SAVE,
                                       do_overwrite_confirmation=True)
        dialog.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Guardar", Gtk.ResponseType.OK)
        folder = place.persistent()
        if folder.is_dir():
            dialog.set_current_folder(str(folder))
        dialog.set_current_name("resultado.txt")
        if dialog.run() == Gtk.ResponseType.OK:
            path = Path(dialog.get_filename())
            path.write_text(self.text(self.output), encoding="utf-8")
            if not str(path).startswith(str(folder)):
                self.say(f"Guardado en {path}. Fuera del Almacenamiento Persistente se borra al apagar Tails.",
                         "Saved. Outside the Persistent Storage it is erased when Tails shuts down.")
            else:
                self.say(f"Guardado en {path}.", "Saved.")
        dialog.destroy()

    def on_keep(self, *_) -> None:
        ok, why = place.can_install()
        if not ok:
            self.say(why)
            return
        self.keep.set_sensitive(False)
        self.say("Copiando Morral al Almacenamiento Persistente…", "Copying Morral to the Persistent Storage…")

        def work():
            try:
                msg = place.install(self.root, progress=lambda m: GLib.idle_add(self.say, "Copiando " + m))
            except OSError as exc:
                msg = str(exc)
                GLib.idle_add(self.keep.set_sensitive, True)
            GLib.idle_add(self.say, msg)
        threading.Thread(target=work, daemon=True).start()

    def on_close(self, *_) -> None:
        self.stopping = True
        self.engine.stop()
        Gtk.main_quit()


def run(root: Path) -> None:
    Window(root)
    Gtk.main()
