import pytest

from morral import place


@pytest.fixture
def tails(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Persistent").mkdir(parents=True)
    dots = tmp_path / "dotfiles"
    dots.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("MORRAL_PERSISTENT", str(home / "Persistent"))
    monkeypatch.setenv("MORRAL_DOTFILES", str(dots))
    return home, dots


def write_sums(root):
    names = [p for p in root.rglob("*") if p.is_file() and p.name != "SHA256SUMS"]
    (root / "SHA256SUMS").write_text("".join(f"{place.sha256(p)}  {p.relative_to(root)}\n" for p in names))


def test_keeping_morral_copies_it_and_adds_it_to_the_menu(root, tails):
    home, dots = tails
    write_sums(root)
    msg = place.install(root)
    target = home / "Persistent" / "Morral"
    assert (target / "models" / "model.gguf").exists() and (target / "abrir-morral").exists()
    assert "Applications menu" in msg
    entry = (dots / ".local/share/applications/morral-comun.desktop").read_text()
    assert f'Exec=sh "{target / "abrir-morral"}"' in entry
    assert (home / ".local/share/applications/morral-comun.desktop").exists()
    assert place.running_installed(target) and not place.running_installed(root)


def test_without_dotfiles_it_says_how_to_keep_the_menu_entry(root, tails, tmp_path):
    _, dots = tails
    dots.rmdir()
    assert "Dotfiles" in place.install(root)


def test_a_damaged_copy_is_caught(root, tails):
    write_sums(root)
    (root / "SHA256SUMS").write_text((root / "SHA256SUMS").read_text().replace(
        place.sha256(root / "models" / "model.gguf"), "0" * 64))
    with pytest.raises(OSError, match="damaged"):
        place.install(root)


def test_without_persistent_storage_it_explains(root, tails, monkeypatch, tmp_path):
    monkeypatch.setenv("MORRAL_PERSISTENT", str(tmp_path / "nowhere"))
    ok, why = place.can_install()
    assert not ok and "desbloquee el Almacenamiento Persistente" in why


needs_ssh = pytest.mark.skipif(not __import__("shutil").which("ssh-keygen"), reason="needs ssh-keygen")


def sign(root, key):
    import subprocess
    pub = (key.parent / (key.name + ".pub")).read_text().split()
    (root / "allowed_signers").write_text(f'comun namespaces="comun-release" {pub[0]} {pub[1]}\n')
    (root / "SHA256SUMS.sig").unlink(missing_ok=True)
    names = [p for p in root.rglob("*") if p.is_file() and p.name not in ("SHA256SUMS", "SHA256SUMS.sig")]
    (root / "SHA256SUMS").write_text("".join(f"{place.sha256(p)}  {p.relative_to(root)}\n" for p in names))
    subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-n", "comun-release", "-f", str(key), str(root / "SHA256SUMS")],
                   check=True)


def new_key(folder, name):
    import subprocess
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / name)], check=True)
    return folder / name


@needs_ssh
def test_a_signed_stick_records_its_key_and_later_sticks_must_match(root, tails, tmp_path):
    home, _ = tails
    first, other = new_key(tmp_path, "first"), new_key(tmp_path, "other")
    sign(root, first)
    msg = place.install(root)
    assert "SHA256:" in msg and (home / "Persistent" / "Morral" / place.SIGNER).exists()
    sign(root, first)
    place.install(root)                    # an update signed by the same key
    sign(root, other)
    with pytest.raises(OSError, match="same key"):
        place.install(root)
    (root / "SHA256SUMS.sig").unlink()
    with pytest.raises(OSError, match="same key"):
        place.install(root)                # unsigned after a signed one


@needs_ssh
def test_a_signed_stick_with_a_changed_or_extra_file_is_refused(root, tails, tmp_path):
    key = new_key(tmp_path, "k")
    sign(root, key)
    (root / "extra.sh").write_text("echo hi")
    with pytest.raises(OSError, match="doesn't cover"):
        place.install(root)
    (root / "extra.sh").unlink()
    (root / "abrir-morral").write_text("changed")
    with pytest.raises(OSError):
        place.install(root)
