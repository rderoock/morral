"""Entry point on the stick: app/run.py. Adds app/ to the path so morral and comun import."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True   # leave nothing on the stick

from morral.__main__ import main  # noqa: E402

main()
