"""Where Morral is running from, and copying it into Tails' Persistent Storage."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

NAME = "Morral"


def config(root: Path) -> dict:
    return json.loads((root / "morral.json").read_text(encoding="utf-8"))


def on_tails() -> bool:
    try:
        return 'NAME="Tails"' in Path("/etc/os-release").read_text()
    except OSError:
        return False


def persistent() -> Path:
    return Path(os.environ.get("MORRAL_PERSISTENT", Path.home() / "Persistent"))


def dotfiles() -> Path:
    return Path(os.environ.get("MORRAL_DOTFILES", "/live/persistence/TailsData_unlocked/dotfiles"))


def installed_root() -> Path:
    return persistent() / NAME


def running_installed(root: Path) -> bool:
    return root.resolve() == installed_root().resolve()


def can_install() -> tuple[bool, str]:
    """Whether Morral can be kept in this Tails, and if not why (es / en)."""
    p = persistent()
    if not p.is_dir() or not os.access(p, os.W_OK):
        return False, ("Para guardar Morral, desbloquee el Almacenamiento Persistente al iniciar Tails. / "
                       "To keep Morral, unlock the Persistent Storage when Tails starts.")
    return True, ""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def checksums(root: Path) -> dict[str, str]:
    sums = {}
    path = root / "SHA256SUMS"
    if path.exists():
        for line in path.read_text().splitlines():
            digest, _, name = line.partition("  ")
            if name:
                sums[name.strip()] = digest.strip()
    return sums


def verify(root: Path, names: list[str]) -> list[str]:
    """Files among `names` whose checksum doesn't match SHA256SUMS."""
    sums = checksums(root)
    return [n for n in names if n in sums and sha256(root / n) != sums[n]]


SIGNER = ".firma"   # the stick's signing key, recorded the first time Morral is kept


def signature_ok(root: Path, allowed: Path) -> bool:
    """SHA256SUMS.sig checks out against the key in `allowed` (an ssh allowed_signers file)."""
    sig, sums = root / "SHA256SUMS.sig", root / "SHA256SUMS"
    if not (sig.exists() and sums.exists() and allowed.exists()):
        return False
    try:
        with open(sums, "rb") as data:
            done = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(allowed), "-I", "comun",
                                   "-n", "comun-release", "-s", str(sig)], stdin=data, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def fingerprint(allowed: Path) -> str:
    fields = allowed.read_text().split()
    try:
        done = subprocess.run(["ssh-keygen", "-lf", "-"], input=" ".join(fields[-2:]) + "\n",
                              capture_output=True, text=True, timeout=10)
        return done.stdout.split()[1]
    except (OSError, subprocess.SubprocessError, IndexError):
        return "?"


def check_signature(source: Path, target: Path) -> Path | None:
    """Refuse a stick whose signature doesn't hold, or that isn't signed by the key recorded at first install.
    Returns the allowed_signers file to record, or None for an unsigned stick."""
    recorded = target / SIGNER
    if recorded.exists():
        if not signature_ok(source, recorded):
            raise OSError("Esta memoria no está firmada por la misma persona que la copia guardada; no se copió nada. / "
                          "This stick is not signed by the same key as the kept copy; nothing was copied.")
        return recorded
    if (source / "SHA256SUMS.sig").exists():
        if not signature_ok(source, source / "allowed_signers"):
            raise OSError("La firma de esta memoria no es válida; no se copió nada. / "
                          "This stick's signature is not valid; nothing was copied.")
        return source / "allowed_signers"
    return None


DESKTOP = """[Desktop Entry]
Type=Application
Name=Morral Común
Comment=Traducir, resumir y escribir sin internet / Translate, summarize and write offline
Exec=sh "{run}"
Icon=accessories-text-editor
Terminal=false
Categories=Office;Utility;
"""


def menu_entry(root: Path) -> str:
    return DESKTOP.format(run=root / "abrir-morral")


def install(source: Path, progress=lambda *_: None) -> str:
    """Copy Morral into Persistent/Morral and add it to the menu. Returns a message (es / en)."""
    ok, why = can_install()
    if not ok:
        raise OSError(why)
    target = installed_root()
    needed = sum(f.stat().st_size for f in source.rglob("*") if f.is_file())
    if shutil.disk_usage(persistent()).free < needed + 200_000_000:
        raise OSError(f"No hay espacio: hacen falta {needed // 1_000_000} MB en el Almacenamiento Persistente. / "
                      f"Not enough space: {needed // 1_000_000} MB are needed in the Persistent Storage.")
    signer = check_signature(source, target)
    files = [f for f in source.rglob("*") if f.is_file() and "__pycache__" not in f.parts]
    if signer:
        listed = checksums(source)
        unlisted = [str(f.relative_to(source)) for f in files
                    if f.name not in ("SHA256SUMS", "SHA256SUMS.sig") and str(f.relative_to(source)) not in listed]
        if unlisted:
            raise OSError("Hay archivos que la firma no cubre / Files the signature doesn't cover: " + ", ".join(unlisted))
    target.mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(files, 1):
        rel = f.relative_to(source)
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not (dest.exists() and dest.stat().st_size == f.stat().st_size):
            progress(f"{i}/{len(files)} {rel}")
            shutil.copyfile(f, dest)
        shutil.copymode(f, dest)
    bad = verify(target, [str(f.relative_to(source)) for f in files])
    if bad:
        raise OSError("La copia salió mal: " + ", ".join(bad) + " / The copy is damaged.")
    signed = ""
    if signer:
        if signer != target / SIGNER:
            shutil.copyfile(signer, target / SIGNER)
        key = fingerprint(target / SIGNER)
        signed = f" Firma / Signature: {key}"
    entry = menu_entry(target)
    apps = Path.home() / ".local/share/applications"
    apps.mkdir(parents=True, exist_ok=True)
    (apps / "morral-comun.desktop").write_text(entry, encoding="utf-8")
    persist_apps = dotfiles() / ".local/share/applications"
    if dotfiles().is_dir():
        persist_apps.mkdir(parents=True, exist_ok=True)
        (persist_apps / "morral-comun.desktop").write_text(entry, encoding="utf-8")
        return ("Listo. Morral está en el menú de Aplicaciones, también la próxima vez que inicie Tails. / "
                "Done. Morral is in the Applications menu, also the next time Tails starts." + signed)
    return ("Morral quedó guardado en Persistent/Morral y está en el menú por ahora. Para que siga en el menú al "
            "reiniciar, active «Dotfiles» en Aplicaciones > Tails > Almacenamiento Persistente y vuelva a pulsar "
            "este botón. / Morral is saved in Persistent/Morral and in the menu for now. To keep it in the menu "
            "after restarting, turn on Dotfiles in the Persistent Storage settings and press this button again." + signed)
