"""Ses DSP: dünyada olmayan bir ses uretmek icin zincir.

Tum fonksiyonlar saf numpy + stdlib ile calisir; numpy yoksa sinyali oldug gibi gecirir.
"""
from __future__ import annotations

import array
import math
import wave
from pathlib import Path
from typing import Any

try:  # pragma: no cover
    import numpy as np
except Exception:  # pragma: no cover
    np = None  # type: ignore


def _to_float(data: bytes, sampwidth: int) -> "Any":
    if np is None:
        vals = array.array("h")
        vals.frombytes(data[: len(data) // 2 * 2])
        return [v / 32768.0 for v in vals]
    if sampwidth == 2:
        return np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
    if sampwidth == 1:
        return (np.frombuffer(data, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    if sampwidth == 4:
        return np.frombuffer(data, dtype=np.int32).astype(np.float32) / 2147483648.0
    return np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0


def read_wav(path: str | Path) -> tuple[Any, int]:
    """WAV okur -> (tek kanalli float ornekler, ornekleme hizi)."""
    with wave.open(str(path), "rb") as w:
        channels = w.getnchannels()
        width = w.getsampwidth()
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())
    data = _to_float(raw, width)
    if np is not None and channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data, rate


def write_wav(path: str | Path, samples: Any, rate: int = 22050) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if np is not None:
        clipped = np.clip(samples, -1.0, 1.0)
        ints = (clipped * 32767.0).astype(np.int16)
        raw = ints.tobytes()
    else:
        raw = b"".join(
            int(max(-1.0, min(1.0, s)) * 32767).to_bytes(2, "little", signed=True) for s in samples
        )
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(raw)
    return path


def resample(x: Any, out_len: int) -> Any:
    if np is None or len(x) == 0 or out_len <= 0:
        return x
    n_in = len(x)
    idx = np.linspace(0, n_in - 1, num=out_len, dtype=np.float64)
    return np.interp(idx, np.arange(n_in, dtype=np.float64), x).astype(np.float32)


def time_stretch(x: Any, rate: float) -> Any:
    """rate > 1 -> daha hizli (daha kisa), rate < 1 -> yavas (daha uzun).

    Overlap-add (OLA) tabanli zaman esnetme. Analiz adimi (ana_hop) sentez
    adimindan (syn_hop) buyuk oldugunda cikti, beklenenden kisa olur.
    """
    if np is None or abs(rate - 1.0) < 1e-3 or len(x) < 2048:
        return x
    frame = 1024
    syn_hop = frame // 4
    ana_hop = max(1, int(syn_hop * rate))
    win = np.hanning(frame).astype(np.float32)
    n_frames = max(1, (len(x) - frame) // ana_hop + 1)
    out_len = n_frames * syn_hop + frame
    out = np.zeros(out_len, dtype=np.float32)
    norm = np.zeros(out_len, dtype=np.float32)
    for i in range(n_frames):
        start = i * ana_hop
        seg = x[start : start + frame]
        if len(seg) < frame:
            seg = np.pad(seg, (0, frame - len(seg)))
        seg = seg * win
        pos = i * syn_hop
        out[pos : pos + frame] += seg
        norm[pos : pos + frame] += win ** 2
    out = out / np.maximum(norm, 1e-5)
    return out[:out_len]


def pitch_shift(x: Any, semitones: float) -> Any:
    if np is None or abs(semitones) < 0.01:
        return x
    factor = 2.0 ** (semitones / 12.0)
    stretched = resample(x, max(1, int(len(x) / factor)))
    restored = time_stretch(stretched, 1.0 / factor)
    if len(restored) < len(x):
        restored = np.pad(restored, (0, len(x) - len(restored)))
    return restored[: len(x)]


def one_pole_lowpass(x: Any, cutoff: float, rate: int) -> Any:
    if np is None:
        return x
    alpha = 1.0 - math.exp(-2.0 * math.pi * cutoff / rate)
    out = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (float(v) - acc)
        out[i] = acc
    return out


def one_pole_highpass(x: Any, cutoff: float, rate: int) -> Any:
    if np is None:
        return x
    lp = one_pole_lowpass(x, cutoff, rate)
    return x - lp


def ring_modulate(x: Any, freq: float, rate: int, mix: float = 0.5) -> Any:
    if np is None:
        return x
    t = np.arange(len(x), dtype=np.float32) / float(rate)
    carrier = np.sin(2.0 * math.pi * freq * t)
    wet = x * carrier * 0.85
    return ((1.0 - mix) * x + mix * wet).astype(np.float32)


def comb_echo(x: Any, rate: int, delays_ms: tuple[float, ...] = (11.0, 17.0), mix: float = 0.3) -> Any:
    if np is None or mix <= 0:
        return x
    out = x.copy()
    for d in delays_ms:
        dd = int(rate * d / 1000.0)
        if dd <= 0 or dd >= len(x):
            continue
        out[dd:] += x[:-dd] * 0.45
    return ((1.0 - mix) * x + mix * out).astype(np.float32)


def normalize(x: Any, peak: float = 0.95) -> Any:
    if np is None or len(x) == 0:
        return x
    m = float(np.max(np.abs(x))) or 1e-6
    return (x / m * peak).astype(np.float32)


def fade(x: Any, rate: int, ms: int = 12) -> Any:
    if np is None or len(x) == 0:
        return x
    n = min(int(rate * ms / 1000), len(x) // 2)
    if n <= 0:
        return x
    ramp = np.linspace(0.0, 1.0, n, dtype=np.float32)
    out = x.copy()
    out[:n] *= ramp
    out[-n:] *= ramp[::-1]
    return out


DEFAULT_PROFILE: dict[str, Any] = {
    "name": "jarvis-forge",
    "pitch": -1.5,
    "speed": 1.0,
    "metallic": 0.35,
    "robot": 0.25,
    "warmth": 0.55,
    "brightness": 0.5,
}


def forge(samples: Any, rate: int, profile: dict[str, Any] | None = None) -> Any:
    """Profil uygulayarak imzayi degistirir (kendi sesin -> tamamen yeni bir ses)."""
    if np is None or samples is None or len(samples) < 64:
        return samples
    p = dict(DEFAULT_PROFILE)
    p.update(profile or {})
    out = np.asarray(samples, dtype=np.float32)

    speed = float(p.get("speed", 1.0))
    if abs(speed - 1.0) > 0.01:
        out = time_stretch(out, speed)

    pitch = float(p.get("pitch", 0.0))
    if abs(pitch) > 0.01:
        out = pitch_shift(out, pitch)

    metallic = float(np.clip(p.get("metallic", 0.0), 0, 1))
    robot = float(np.clip(p.get("robot", 0.0), 0, 1))
    warmth = float(np.clip(p.get("warmth", 0.5), 0, 1))
    brightness = float(np.clip(p.get("brightness", 0.5), 0, 1))

    if metallic > 0:
        out = ring_modulate(out, 92.0, rate, mix=metallic * 0.55)
    if robot > 0:
        out = ring_modulate(out, 165.0, rate, mix=robot * 0.28)
        out = comb_echo(out, rate, (13.0, 21.0), mix=robot * 0.45)
    if warmth < 0.85:
        out = one_pole_lowpass(out, 1200 + 5200 * warmth, rate)
    if brightness < 0.8:
        out = one_pole_highpass(out, 90 + 140 * (1 - brightness), rate)

    out = normalize(out, 0.92)
    return fade(out, rate, 14)
