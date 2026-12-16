"""Run every currently executable studio phase step from a source checkout."""

import os
import sys
from pathlib import Path

project = Path(__file__).resolve().parents[1]
os.chdir(project)
sys.path.insert(0, str(project))
sys.path.insert(0, str(project / "src"))

from studio.api.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["run-all", *sys.argv[1:]]))
