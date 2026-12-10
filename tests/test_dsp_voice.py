"""Ses DSP zinciri ve profil yonetimi."""
from __future__ import annotations

import math
import wave

import numpy as np

from jarvis import dsp, voice


def _tone(seconds=0.5, freq=220.0, rate=22050):
    t = np.arange(int(rate * seconds)) / rate
    return (0.5 * np.sin(2 * math.pi * freq * t)).astype(np.float32), rate


def test_forge_preserves_length_and_changes_signal():
    x, rate = _tone()
    out = dsp.forge(x, rate, {"pitch": 0, "speed": 1.0, "metallic": 0.8, "robot": 0.6, "warmth": 0.4, "brightness": 0.5})
    assert len(out) == len(x)
    assert not np.allclose(out, x)


def test_pitch_shift_changes_frequency():
    x, rate = _tone(freq=220.0)
    y = dsp.pitch_shift(x, 3.0)
    assert abs(len(y) - len(x)) < rate * 0.05
    spec_x = np.abs(np.fft.rfft(x[:4096]))
    spec_y = np.abs(np.fft.rfft(y[:4096]))
    peak_x = int(np.argmax(spec_x))
    peak_y = int(np.argmax(spec_y))
    assert peak_y > peak_x  # frekans yukseldi


def test_wav_roundtrip(tmp_path):
    x, rate = _tone()
    p = dsp.write_wav(tmp_path / "a.wav", x, rate)
    y, r2 = dsp.read_wav(p)
    assert r2 == rate
    assert abs(len(y) - len(x)) <= 2


def test_profile_save_and_load():
    profile = {"name": "test-profil", "pitch": 2.0, "metallic": 0.9}
    voice.save_profile(profile)
    names = [p["name"] for p in voice.list_profiles()]
    assert "test-profil" in names
