"""PyInstaller giris noktasi: tek dosya .exe uretir."""
from __future__ import annotations

import multiprocessing
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jarvis.desktop import main  # noqa: E402


def _resource_path(*parts: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
