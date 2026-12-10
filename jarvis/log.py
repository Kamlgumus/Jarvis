"""Basit dosya + konsol loglayici."""
from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

from . import config

_configured = False


def setup(level: int = logging.INFO) -> None:
    global _configured
    if _configured:
        return
    config.ensure_dirs()
    root = logging.getLogger("jarvis")
    root.setLevel(level)
    root.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%H:%M:%S")

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    root.addHandler(console)

    try:
        fh = logging.handlers.RotatingFileHandler(
            config.LOG_PATH, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
        )
        fh.setFormatter(fmt)
        root.addHandler(fh)
    except Exception:
        pass

    _configured = True


def get(name: str = "jarvis") -> logging.Logger:
    setup()
    return logging.getLogger(name if name.startswith("jarvis") else f"jarvis.{name}")
