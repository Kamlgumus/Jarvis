"""Kalici hafiza: notlar + konusma gecmisi (JSON)."""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any

from . import config

_lock = threading.RLock()
STOPWORDS = {
    "bir", "bu", "ve", "icin", "ile", "daha", "ne", "mi", "mi", "mi?", "var", "yok",
    "ben", "sen", "o", "biz", "siz", "onlar", "kadar", "sonra", "once", "gibi", "veya",
}


def _load() -> dict[str, Any]:
    config.ensure_dirs()
    path = config.MEMORY_PATH
    if path.exists():
        try:
            data = json.loads(path.read_text("utf-8"))
            data.setdefault("notes", [])
            data.setdefault("turns", [])
            return data
        except Exception:
            pass
    return {"notes": [], "turns": []}


def _store(data: dict[str, Any]) -> None:
    config.ensure_dirs()
    tmp = config.MEMORY_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(config.MEMORY_PATH)


def remember(note: str, tags: list[str] | None = None) -> dict[str, Any]:
    with _lock:
        data = _load()
        entry = {
            "text": note.strip(),
            "tags": tags or [],
            "ts": time.time(),
        }
        data["notes"].append(entry)
        data["notes"] = data["notes"][-2000:]
        _store(data)
        return entry


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[\w\u00C0-\u024F]+", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def recall(query: str, limit: int = 8) -> list[dict[str, Any]]:
    with _lock:
        data = _load()
        notes = data.get("notes", [])
        if not query.strip():
            return notes[-limit:]
        q = _tokens(query)
        scored: list[tuple[float, dict]] = []
        for note in notes:
            t = _tokens(note.get("text", ""))
            if not t:
                continue
            overlap = len(q & t)
            score = overlap / (len(q | t) ** 0.5 + 1e-6)
            if overlap:
                scored.append((score, note))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [n for _, n in scored[:limit]]


def add_turn(role: str, text: str) -> None:
    with _lock:
        data = _load()
        data["turns"].append({"role": role, "text": text, "ts": time.time()})
        data["turns"] = data["turns"][-500:]
        _store(data)


def recent(limit: int = 12) -> list[dict[str, Any]]:
    with _lock:
        return _load().get("turns", [])[-limit:]


def clear() -> None:
    with _lock:
        _store({"notes": [], "turns": []})
