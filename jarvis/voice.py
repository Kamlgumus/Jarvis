"""Ses: benzersiz ses uretimi (Voice Forge) + konusma tanima (STT)."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

from . import config, dsp
from .log import get

log = get("voice")


class VoiceError(RuntimeError):
    pass


# --------------------------------------------------------------------- profiller
def profile_path(name: str) -> Path:
    safe = "".join(ch for ch in name if ch.isalnum() or ch in "-_") or "jarvis-forge"
    return config.VOICE_DIR / f"{safe}.json"


def list_profiles() -> list[dict[str, Any]]:
    out = []
    if config.VOICE_DIR.exists():
        for f in sorted(config.VOICE_DIR.glob("*.json")):
            try:
                out.append(json.loads(f.read_text("utf-8")))
            except Exception:
                continue
    if not out:
        out.append({**dsp.DEFAULT_PROFILE, "builtin": True})
    return out


def save_profile(profile: dict[str, Any]) -> dict[str, Any]:
    config.ensure_dirs()
    name = profile.get("name") or "jarvis-forge"
    path = profile_path(name)
    path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), "utf-8")
    return profile


def active_profile() -> dict[str, Any]:
    cfg = config.load()
    name = cfg.get("tts", {}).get("profile", "jarvis-forge")
    path = profile_path(name)
    prof = dict(dsp.DEFAULT_PROFILE)
    if path.exists():
        try:
            prof.update(json.loads(path.read_text("utf-8")))
        except Exception:
            pass
    else:
        prof.update(cfg.get("tts", {}) or {})
    prof.setdefault("name", name)
    return prof


# --------------------------------------------------------------------- TTS araclar
def _ffmpeg() -> str | None:
    return shutil.which("ffmpeg")


def _piper_binary() -> str | None:
    env = os.environ.get("PIPER_BIN")
    if env and Path(env).exists():
        return env
    found = shutil.which("piper")
    if found:
        return found
    local = config.HOME / "bin" / ("piper.exe" if os.name == "nt" else "piper")
    if local.exists():
        return str(local)
    return None


def _piper_model() -> Path | None:
    env = os.environ.get("PIPER_MODEL")
    if env and Path(env).exists():
        return Path(env)
    voice_dir = config.VOICE_DIR / "piper"
    if voice_dir.exists():
        models = sorted(voice_dir.glob("*.onnx"))
        if models:
            return models[0]
    return None


def _synthesize_piper(text: str, profile: dict[str, Any]) -> Path:
    binary = _piper_binary()
    model = _piper_model()
    if not binary or not model:
        raise VoiceError("Piper kurulu degil (bkz. docs/SES_FORGE.md)")
    out = config.CACHE_DIR / f"tts_{os.getpid()}_{int(asyncio.get_event_loop().time() * 1000)}.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    attempts = [
        [binary, "--model", str(model), "--output_file", str(out)],
        [binary, "-m", str(model), "-f", str(out)],
    ]
    last_err = ""
    for cmd in attempts:
        try:
            proc = subprocess.run(
                cmd, input=text.encode("utf-8"), capture_output=True, timeout=180
            )
        except Exception as exc:  # pragma: no cover
            last_err = str(exc)
            continue
        if proc.returncode == 0 and out.exists():
            return out
        last_err = (proc.stderr or b"").decode("utf-8", "ignore")[-300:]
    out.unlink(missing_ok=True)
    raise VoiceError(f"Piper hatasi: {last_err}")


async def _synthesize_edge(text: str, profile: dict[str, Any]) -> Path:
    try:
        import edge_tts  # type: ignore
    except Exception as exc:
        raise VoiceError("edge-tts kurulu degil") from exc
    voice = profile.get("edge_voice") or config.get("tts.edge_voice", "tr-TR-EmelNeural")
    pitch = float(profile.get("pitch", 0.0))
    speed = float(profile.get("speed", 1.0))
    rate = f"{int((speed - 1.0) * 100):+d}%"
    pitch_hz = f"{int(pitch * 8):+d}Hz"
    out = config.CACHE_DIR / f"tts_{os.getpid()}_{id(text)}.mp3"
    out.parent.mkdir(parents=True, exist_ok=True)
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch_hz, volume="+0%")
    await comm.save(str(out))
    return out


def _synthesize_sapi(text: str, profile: dict[str, Any]) -> Path | None:
    """Windows sistem sesi (SAPI) - ek paket gerektirmez."""
    if os.name != "nt":
        return None
    out = config.CACHE_DIR / f"sapi_{os.getpid()}_{abs(hash(text))}.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    safe = text.replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate = {int((float(profile.get('speed', 1.0)) - 1) * 4)}; "
        f"$s.SetOutputToWaveFile('{out}'); "
        f"$s.Speak('{safe}'); $s.Dispose();"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True,
            timeout=120,
        )
    except Exception as exc:
        log.warning("SAPI hatasi: %s", exc)
        return None
    return out if out.exists() else None


def _apply_forge(wav_path: Path, profile: dict[str, Any]) -> tuple[Path, str]:
    """WAV icindeki sesi profile gore isle; mp3 ise ffmpeg ile once WAV'a cevir."""
    if wav_path.suffix.lower() == ".wav":
        samples, rate = dsp.read_wav(wav_path)
        if len(samples) < 64:
            return wav_path, "wav"
        processed = dsp.forge(samples, rate, profile)
        out = wav_path.with_name(wav_path.stem + "_forged.wav")
        dsp.write_wav(out, processed, rate)
        return out, "wav"
    ffmpeg = _ffmpeg()
    if not ffmpeg:
        return wav_path, "mp3"
    wav = wav_path.with_suffix(".wav")
    try:
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-i", str(wav_path), "-ar", "22050", "-ac", "1", str(wav)],
            capture_output=True,
            timeout=180,
        )
        samples, rate = dsp.read_wav(wav)
        if len(samples) < 64:
            return wav_path, "mp3"
        processed = dsp.forge(samples, rate, profile)
        out = wav.with_name(wav.stem + "_forged.wav")
        dsp.write_wav(out, processed, rate)
        return out, "wav"
    except Exception as exc:
        log.warning("ffmpeg/forge hatasi: %s", exc)
        return wav_path, "mp3"


class Speaker:
    """Metni sese cevirir ve diskinte gecici dosya uretir."""

    def __init__(self, profile: dict[str, Any] | None = None) -> None:
        self.profile = profile or active_profile()

    def _providers(self) -> list[str]:
        cfg = config.load()
        pref = (cfg.get("tts", {}) or {}).get("provider", "auto")
        if pref != "auto":
            return [pref]
        order = []
        if _piper_binary() and _piper_model():
            order.append("piper")
        if _ffmpeg():
            order.append("edge")
        order += ["edge", "sapi", "system"]
        seen, out = set(), []
        for p in order:
            if p not in seen:
                seen.add(p)
                out.append(p)
        return out

    async def synthesize(self, text: str) -> dict[str, Any]:
        text = (text or "").strip()
        if not text:
            return {"ok": False, "error": "Bos metin"}
        errors: list[str] = []
        for provider in self._providers():
            try:
                if provider == "piper":
                    raw = _synthesize_piper(text, self.profile)
                elif provider == "edge":
                    raw = await _synthesize_edge(text, self.profile)
                elif provider == "sapi":
                    raw = _synthesize_sapi(text, self.profile)
                else:
                    raw = None
                if raw is None or not raw.exists():
                    continue
                final, fmt = _apply_forge(raw, self.profile)
                return {
                    "ok": True,
                    "provider": provider,
                    "format": fmt,
                    "path": str(final),
                    "bytes": final.stat().st_size,
                }
            except Exception as exc:
                errors.append(f"{provider}: {exc}")
                log.warning("TTS %s basarisiz: %s", provider, exc)
        return {"ok": False, "error": "; ".join(errors) or "Kullanilabilir TTS yok"}

    def speak_sync(self, text: str) -> dict[str, Any]:
        return asyncio.run(self.synthesize(text))


# ---------------------------------------------------------------------- STT
def record_wav(path: str | Path, seconds: float = 8.0, rate: int = 16000) -> Path:
    try:
        import sounddevice as sd  # type: ignore
        import numpy as np  # type: ignore
    except Exception as exc:
        raise VoiceError("Mikrofon icin 'sounddevice' ve 'numpy' gerekli") from exc
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = int(rate * seconds)
    with sd.InputStream(samplerate=rate, channels=1, dtype="float32") as stream:
        data, _ = stream.read(frames)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(data[:, 0], -1, 1) * 32767).astype(np.int16).tobytes())
    return path


def transcribe(wav_path: str | Path, model_size: str | None = None) -> str:
    """Yerel STT: once faster-whisper, sonra vosk, yoksa hata."""
    wav_path = str(wav_path)
    size = model_size or config.get("stt.model", "tiny")
    try:
        from faster_whisper import WhisperModel  # type: ignore

        model = WhisperModel(size, device="cpu", compute_type="int8")
        segments, _ = model.transcribe(
            wav_path, language=config.get("stt.language", "tr"), vad_filter=True
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
        if text:
            return text
    except Exception as exc:
        log.warning("faster-whisper hatasi: %s", exc)
    try:
        import json as _json

        import vosk  # type: ignore

        model_path = config.HOME / "models" / "vosk-model-small-tr"
        if not model_path.exists():
            raise VoiceError("Vosk modeli yok")
        vosk.SetLogLevel(-1)
        model = vosk.Model(str(model_path))
        with wave.open(wav_path, "rb") as w:
            data = w.readframes(w.getnframes())
        result = _json.loads(model.KaldiRecognizer(model, w.getframerate()).Accept(data))
        return (result.get("text") or "").strip()
    except Exception as exc:
        log.warning("vosk hatasi: %s", exc)
    raise VoiceError("Yerel STT yok (faster-whisper kurulu degil). Tarayici sesini kullan.")
