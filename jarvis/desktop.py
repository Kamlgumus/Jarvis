"""Masaustu kabugu: pywebview penceresi + push-to-talk (Alt+Space) + ses cikisi."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any

from . import config, voice
from .log import get

log = get("desktop")

HOTKEY = "alt+space"
_recording = {"active": False, "stop": threading.Event()}


def _post_json(url: str, payload: dict[str, Any], timeout: float = 180.0) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_json(url: str, timeout: float = 30.0) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def play_audio(path: str) -> None:
    """WAV/MP3 dosyasini calar (Windows: winsound, digerleri: aplay/afplay)."""
    if not path or not Path(path).exists():
        return
    if os.name == "nt":
        try:
            import winsound

            winsound.PlaySound(str(path), winsound.SND_FILENAME)
            return
        except Exception as exc:
            log.warning("winsound hatasi: %s", exc)
    for cmd in (["aplay", "-q", path], ["afplay", path], ["paplay", path]):
        if shutil.which(cmd[0]):
            try:
                subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                continue
    try:
        import sounddevice as sd  # type: ignore
        import numpy as np  # type: ignore

        with wave.open(path, "rb") as w:
            data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            sd.play(data.astype(np.float32) / 32768.0, w.getframerate())
    except Exception as exc:
        log.warning("Ses calinamadi: %s", exc)


def _record_loop() -> None:
    cfg = config.load()
    path = config.CACHE_DIR / "ptt.wav"
    try:
        voice.record_wav(path, seconds=12.0)
    except Exception as exc:
        log.warning("Kayit hatasi: %s", exc)
        return
    try:
        with open(path, "rb") as f:
            data = f.read()
        boundary = "----jarvisboundary"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="mic.wav"\r\n'
            "Content-Type: audio/wav\r\n\r\n"
        ).encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{cfg.get('server', {}).get('port', 8765)}/api/stt",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        with urllib.request.urlopen(req, timeout=300) as resp:
            result = json.loads(resp.read().decode("utf-8"))
        text = (result.get("text") or "").strip()
        if not text:
            log.info("Ses taninmadi")
            return
        log.info("Sesten gelen komut: %s", text)
        reply = _post_json(
            f"http://127.0.0.1:{cfg.get('server', {}).get('port', 8765)}/api/chat",
            {"text": text},
        )
        speech = _post_json(
            f"http://127.0.0.1:{cfg.get('server', {}).get('port', 8765)}/api/tts",
            {"text": reply.get("reply", "")},
        )
        if speech.get("ok"):
            play_audio(speech["path"])
    except Exception as exc:
        log.warning("Push-to-talk hatasi: %s", exc)


def _ptt_thread() -> None:
    try:
        import keyboard  # type: ignore
    except Exception:
        log.info("push-to-talk icin 'keyboard' paketi yok (kurulmadi)")
        return

    def toggle():
        if _recording["active"]:
            return
        _recording["active"] = True
        threading.Thread(target=_record_loop, daemon=True).start()

    try:
        keyboard.add_hotkey(HOTKEY, toggle, suppress=False)
        log.info("Push-to-talk aktif: %s", HOTKEY)
        keyboard.wait()
    except Exception as exc:
        log.warning("Hotkey hatasi: %s", exc)


def start_server_background(host: str = "127.0.0.1", port: int = 8765) -> threading.Thread:
    import uvicorn

    from .server import app

    cfg = uvicorn.Config(app, host=host, port=port, log_level="warning")
    server = uvicorn.Server(cfg)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    return thread


def main() -> None:
    cfg = config.load()
    server_cfg = cfg.get("server", {}) or {}
    port = int(server_cfg.get("port", 8765))
    host = "0.0.0.0" if server_cfg.get("allow_lan", True) else "127.0.0.1"
    url = f"http://127.0.0.1:{port}"

    try:
        import webview  # type: ignore
        has_webview = True
    except Exception as exc:
        has_webview = False
        log.warning("pywebview kullanilamiyor (%s); tarayici modunda calisacak", exc)

    if not has_webview:
        print("pywebview bulunamadi. Tarayicida ac: " + url)
        from .server import run

        run(host=host, port=port)
        return

    start_server_background(host=host, port=port)
    time.sleep(1.5)
    threading.Thread(target=_ptt_thread, daemon=True).start()

    try:
        window = webview.create_window(
            "J.A.R.V.I.S",
            url,
            width=1360,
            height=860,
            min_size=(980, 640),
            background_color="#03080f",
            text_select=True,
            frameless=False,
            easy_drag=False,
        )
        webview.start()
    except Exception as exc:
        log.error("Pencere acilamadi: %s", exc)
        print("Pencere acilamadi ama sunucu calisiyor: " + url)
        while True:
            time.sleep(3600)


if __name__ == "__main__":
    main()
