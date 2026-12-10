"""Uygulama ayarlari: tek JSON dosyasi, ~/.jarvis/config.json."""
from __future__ import annotations

import json
import os
import platform
import threading
from pathlib import Path
from typing import Any

APP_NAME = "Jarvis"
HOME = Path(os.environ.get("JARVIS_HOME", Path.home() / ".jarvis")).expanduser()
CONFIG_PATH = HOME / "config.json"
MEMORY_PATH = HOME / "memory.json"
LOG_PATH = HOME / "jarvis.log"
VOICE_DIR = HOME / "voices"
CACHE_DIR = HOME / "cache"

SYSTEM_PROMPT_TR = """Sen Jarvis'sin: Turkce konusan, sadik ve cakistirici bir kişisel yapay zeka asistani.
Kurallar:
- Her zaman Turkce yaz. Kisa, net ve net bir dille konus; gereksiz uzatma.
- Sana bir komut verildiginde once kisa bir onay ver, sonra isi yap.
- Mevcut araclarin: sistem uygulamalari, ekran goruntusu, ses, dosyalar, web arama, hava durumu, haber, hatirlatma, not tutma.
- Bir arac kullanacaksan sadece araci cagir; arac sonucu gelmeden sonucu uydurma.
- Bilmediğin seyi uydurma; bilgi yoksa "bilmiyorum" de.
- Kullaniciyi "Patron" diye seslen. Kendini "Jarvis" diye tanit.
- Tehlikeli isler (silme, kapatma, para transferi) icin once onay iste.
"""

DEFAULT_CONFIG: dict[str, Any] = {
    "provider": "gemini",
    "api_keys": {"gemini": "", "openrouter": "", "groq": ""},
    "models": {
        "gemini": "gemini-2.5-flash",
        "openrouter": "meta-llama/llama-3.3-70b-instruct:free",
        "groq": "llama-3.3-70b-versatile",
        "ollama": "llama3.2:3b",
        "lmstudio": "local-model",
    },
    "tts": {
        "profile": "jarvis-forge",
        "provider": "auto",          # auto | piper | edge | pyttsx3 | system
        "edge_voice": "tr-TR-EmelNeural",
        "pitch": -1.5,               # yarim ton
        "speed": 1.0,
        "metallic": 0.35,
        "robot": 0.25,
        "warmth": 0.55,
        "sample_rate": 22050,
    },
    "stt": {"model": "tiny", "language": "tr", "silence_threshold": 0.012},
    "wake_word": {"enabled": False},
    "server": {"host": "127.0.0.1", "port": 8765, "allow_lan": True},
    "agent": {"max_steps": 6, "system_prompt": SYSTEM_PROMPT_TR, "web_search": True},
    "user": {"name": "Patron"},
    "ui": {"boot_animation": True, "particle_count": 90},
}

_lock = threading.RLock()


def ensure_dirs() -> None:
    for d in (HOME, VOICE_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)


def _deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def load() -> dict[str, Any]:
    with _lock:
        ensure_dirs()
        if CONFIG_PATH.exists():
            try:
                return _deep_merge(DEFAULT_CONFIG, json.loads(CONFIG_PATH.read_text("utf-8")))
            except Exception:
                pass
        return json.loads(json.dumps(DEFAULT_CONFIG))


def save(cfg: dict[str, Any]) -> dict[str, Any]:
    with _lock:
        ensure_dirs()
        merged = _deep_merge(DEFAULT_CONFIG, cfg or {})
        tmp = CONFIG_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(merged, ensure_ascii=False, indent=2), "utf-8")
        tmp.replace(CONFIG_PATH)
        return merged


def update(patch: dict[str, Any]) -> dict[str, Any]:
    with _lock:
        cfg = load()
        cfg = _deep_merge(cfg, patch)
        return save(cfg)


def get(path: str, default: Any = None) -> Any:
    node: Any = load()
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def set_value(path: str, value: Any) -> dict[str, Any]:
    with _lock:
        cfg = load()
        parts = path.split(".")
        node = cfg
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value
        return save(cfg)


def describe() -> dict[str, Any]:
    cfg = load()
    keys = cfg.get("api_keys", {})
    return {
        "provider": cfg.get("provider"),
        "model": cfg.get("models", {}).get(cfg.get("provider"), ""),
        "keys_present": {k: bool(v) for k, v in keys.items()},
        "platform": platform.system(),
        "version": "1.0.0",
        "home": str(HOME),
        "voice_profile": cfg.get("tts", {}).get("profile"),
    }


def data_dir() -> Path:
    return HOME


def safe_env(name: str, default: str = "") -> str:
    return os.environ.get(name, default) or default
