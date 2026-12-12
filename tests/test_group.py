"""Opening the group's package from Sala."""
import datetime as dt
import hashlib
import json
import shutil

import pytest

from comun import package
from morral import group, place

pytestmark = pytest.mark.skipif(not shutil.which("gpg"), reason="needs gpg")


def make(tmp_path, after="2027-03-01"):
    manifest = {"format": package.FORMAT, "group": "Asamblea del barrio", "made": "2026-12-12",
                "documents": [{"file": "documentos/a.md", "title": "Asamblea 1 de diciembre", "delete_after": after}],
                "speech": [], "words": "palabras.txt"}
    files = {"manifest.json": json.dumps(manifest).encode(), "carta.md": b"rules",
             "palabras.txt": "tequio\nasamblea = assembly\n".encode(), "documentos/a.md": "# Asamblea\nAcuerdos.".encode()}
    files["SHA256SUMS"] = "".join(f"{hashlib.sha256(files[p]).hexdigest()}  {p}\n" for p in sorted(files)).encode()
    path = tmp_path / "barrio.comun"
    path.write_bytes(package.encrypt(package.pack(files), "bako-mire"))
    return path


def test_from_the_stick_the_package_lives_in_memory(root, tmp_path, monkeypatch):
    monkeypatch.setenv("MORRAL_PERSISTENT", str(tmp_path / "persistent"))
    g, kept = group.open_package(root, make(tmp_path), " bako-mire ", dt.date(2026, 12, 12))
    assert not kept and g.name == "Asamblea del barrio"
    assert [w.term for w in g.words] == ["tequio", "asamblea"] and g.words[1].translation == "assembly"
    assert g.text("documentos/a.md").startswith("# Asamblea")
    with pytest.raises(package.PackageError):
        group.open_package(root, make(tmp_path), "wrong", dt.date(2026, 12, 12))


def test_kept_package_loses_minutes_on_their_date(tmp_path, monkeypatch):
    persistent = tmp_path / "persistent"
    monkeypatch.setenv("MORRAL_PERSISTENT", str(persistent))
    installed = place.installed_root()
    installed.mkdir(parents=True)
    g, kept = group.open_package(installed, make(tmp_path), "bako-mire", dt.date(2026, 12, 12))
    assert kept and (installed / group.KEPT).exists()
    later, gone = group.load_kept(installed, dt.date(2027, 3, 2))
    assert gone == ["documentos/a.md"] and later.documents == []
    assert b"Acuerdos" not in (installed / group.KEPT).read_bytes()
    assert later.words
