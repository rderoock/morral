import json
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "vendor")]


def build_root(folder: Path) -> Path:
    """A Morral folder like the stick's, with the stand-in engine and a dummy model."""
    (folder / "engine").mkdir(parents=True)
    (folder / "models").mkdir()
    engine = folder / "engine" / "llamafile-test"
    engine.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{REPO / "tests" / "fake_llamafile.py"}" "$@"\n')
    (folder / "models" / "model.gguf").write_bytes(b"GGUF" + b"\0" * 1000)
    (folder / "morral.json").write_text(json.dumps({"engine": engine.name, "model": "model.gguf",
                                                    "name": "test", "args": []}))
    app = folder / "app"
    shutil.copytree(REPO / "morral", app / "morral", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(REPO / "vendor" / "comun", app / "comun", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(REPO / "stick" / "run.py", app / "run.py")
    shutil.copy(REPO / "stick" / "abrir-morral", folder / "abrir-morral")
    return folder


@pytest.fixture
def root(tmp_path):
    return build_root(tmp_path / "MORRAL")
