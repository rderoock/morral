"""The group's package from Sala: its words, approved minutes, speech models and translation add-ons, as its charter allows.

Opened with the passphrase Sala showed. If Morral is kept in the Persistent Storage, the opened package
is kept there too (Tails encrypts that storage); otherwise it lives in memory until Morral closes.
Minutes are deleted on the date the group's charter set, every time Morral starts.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from comun import package
from comun.prompts import Word

from . import place

KEPT = "paquete.tar"


class Group:
    def __init__(self, files: dict[str, bytes]):
        self.files = files
        self.manifest = json.loads(files["manifest.json"])

    @property
    def name(self) -> str:
        return self.manifest.get("group") or "?"

    @property
    def words(self) -> list[Word]:
        out = []
        for line in self.files.get("palabras.txt", b"").decode("utf-8", "replace").splitlines():
            term, _, translation = line.partition("=")
            if term.strip():
                out.append(Word(term.strip(), translation.strip()))
        return out

    @property
    def documents(self) -> list[dict]:
        return list(self.manifest.get("documents", []))

    def addons_for(self, base: str | None) -> list[dict]:
        """Translation add-ons in the package that were trained on `base`, the text model on this stick."""
        return [a for a in self.manifest.get("addons", []) if base and a.get("base") == base and a["file"] in self.files]

    def text(self, path: str) -> str:
        return self.files[path].decode("utf-8", "replace")

    def summary(self) -> tuple[str, str]:
        n_words, n_docs = len(self.words), len(self.documents)
        return (f"Paquete de {self.name} ({self.manifest.get('made')}): {n_words} palabras, {n_docs} actas.",
                f"{self.name}'s package ({self.manifest.get('made')}): {n_words} words, {n_docs} minutes.")


def kept_path(root: Path) -> Path | None:
    """Where the opened package is kept, or None when Morral runs from the stick (memory only)."""
    return place.installed_root() / KEPT if place.running_installed(root) else None


def _keep(root: Path, files: dict[str, bytes]) -> bool:
    path = kept_path(root)
    if path is None:
        return False
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(package.pack(files))
    tmp.replace(path)
    return True


def open_package(root: Path, path: Path, secret: str, today: dt.date | None = None) -> tuple[Group, bool]:
    """Decrypt and check a .comun file. Returns the group and whether it was kept in Persistent Storage."""
    files = package.unpack(package.decrypt(Path(path).read_bytes(), secret.strip()))
    files, _ = package.prune(files, today)
    return Group(files), _keep(root, files)


def load_kept(root: Path, today: dt.date | None = None) -> tuple[Group | None, list[str]]:
    """The package kept from an earlier session, with expired minutes deleted from it."""
    path = kept_path(root)
    if path is None or not path.exists():
        return None, []
    files, gone = package.prune(package.unpack(path.read_bytes()), today)
    if gone:
        _keep(root, files)
    return Group(files), gone


def forget(root: Path) -> None:
    path = kept_path(root)
    if path is not None and path.exists():
        path.unlink()
