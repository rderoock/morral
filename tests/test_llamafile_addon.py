"""The real llamafile with a tiny model and add-on: loaded switched off, applied for one request.

Skipped unless MORRAL_LLAMAFILE points at a llamafile program (the manual and CI jobs set it).
"""
import json
import os
import shutil
from pathlib import Path

import pytest

from morral.engine import Engine

LLAMAFILE = os.environ.get("MORRAL_LLAMAFILE")
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.skipif(not LLAMAFILE, reason="needs the real llamafile (MORRAL_LLAMAFILE)")
def test_the_real_llamafile_applies_an_addon_only_when_a_request_asks(tmp_path):
    root = tmp_path / "MORRAL"
    (root / "engine").mkdir(parents=True)
    (root / "models").mkdir()
    shutil.copy(LLAMAFILE, root / "engine" / "llamafile-real")
    shutil.copy(FIXTURES / "tiny-base.gguf", root / "models" / "tiny-base.gguf")
    config = {"engine": "llamafile-real", "model": "tiny-base.gguf", "name": "tiny", "context": 512, "args": []}
    engine = Engine(root, config, log=print)
    engine.start(timeout=180, addons={"complementos/tiny.gguf": (FIXTURES / "tiny-addon.gguf").read_bytes()})
    try:
        def ask(**kw):
            return "".join(engine.chat("ñuu savi", "ñuu savi", max_tokens=12, temperature=0, **kw))

        off, default, on = ask(), ask(), ask(addon=0)
        assert off and off == default
        assert on and on != off
    finally:
        engine.stop()
