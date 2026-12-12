import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_a_stick_folder_runs_on_its_own(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    engine = cache / "llamafile-test"
    engine.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{REPO / "tests" / "fake_llamafile.py"}" "$@"\n')
    model = cache / "test.gguf"
    model.write_bytes(b"GGUF" + b"\0" * 100)
    digest = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (engine, model)}
    listing = tmp_path / "models.txt"
    listing.write_text(f"engine  {engine.name}  https://example.invalid/e  {digest[engine]}\n"
                       f"test-model  {model.name}  https://example.invalid/m  {digest[model]}  --no-jinja\n")
    env = {"MORRAL_CACHE": str(cache), "MORRAL_MODELS": str(listing), "PATH": "/usr/bin:/bin"}
    out = tmp_path / "MORRAL"
    words = tmp_path / "nuestras-palabras.txt"
    words.write_text("tequio\nasamblea = assembly\n")
    done = subprocess.run([sys.executable, str(REPO / "scripts" / "make_stick.py"), "--folder", str(out),
                           "--words", str(words)], env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    assert (out / "palabras.txt").read_text() == words.read_text()
    config = json.loads((out / "morral.json").read_text())
    assert config["model"] == "test.gguf" and config["args"] == ["--no-jinja"]
    sums = (out / "SHA256SUMS").read_text()
    assert "models/test.gguf" in sums and "app/comun/prompts.py" in sums
    assert (out / "LEEME.txt").exists() and (out / "abrir-morral").stat().st_mode & 0o111
    # The stick's own launcher, in the terminal version.
    run = subprocess.run(["sh", str(out / "abrir-morral"), "--text"], input="4\nUna asamblea larga.\nFIN\n\n",
                         capture_output=True, text=True, timeout=60)
    assert "ECO: Una asamblea larga." in run.stdout, run.stdout + run.stderr


def test_a_wrong_download_is_refused(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "llamafile-test").write_text("not the real thing")
    listing = tmp_path / "models.txt"
    listing.write_text(f"engine  llamafile-test  https://example.invalid/e  {'0' * 64}\nm  m.gguf  https://x.invalid  {'0' * 64}\n")
    done = subprocess.run([sys.executable, str(REPO / "scripts" / "make_stick.py"), "--folder", str(tmp_path / "o")],
                          env={"MORRAL_CACHE": str(cache), "MORRAL_MODELS": str(listing), "PATH": "/usr/bin:/bin"},
                          capture_output=True, text=True, timeout=60)
    assert done.returncode != 0 and "does not match its pinned fingerprint" in done.stderr
    assert not (cache / "llamafile-test").exists()


def test_a_model_line_can_name_the_model_an_addon_must_match(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_stick", REPO / "scripts" / "make_stick.py")
    make_stick = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_stick)
    listing = tmp_path / "models.txt"
    listing.write_text("m1  a.gguf  http://x/a  " + "0" * 64 + "  --ctx-size 2048  base=Qwen/Qwen3-4B\n"
                       "m2  b.gguf  http://x/b  " + "1" * 64 + "\n")
    monkeypatch.setenv("MORRAL_MODELS", str(listing))
    items = make_stick.catalog()
    assert items["m1"]["base"] == "Qwen/Qwen3-4B" and items["m1"]["args"] == ["--ctx-size", "2048"]
    assert items["m2"]["base"] is None and items["m2"]["args"] == []
