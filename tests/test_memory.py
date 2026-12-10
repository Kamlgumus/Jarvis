"""Kalici hafiza: not kaydetme ve geri cagirma."""
from __future__ import annotations

from jarvis import memory


def test_remember_and_recall():
    memory.remember("Yarın saat 10 toplantı var", tags=["is"])
    memory.remember("Proje bitiş tarihi 15 Aralık")
    hits = memory.recall("toplantı")
    assert hits
    assert any("toplantı" in h["text"] for h in hits)


def test_turns_are_stored():
    memory.add_turn("user", "merhaba")
    memory.add_turn("assistant", "selam")
    turns = memory.recent(4)
    assert turns[-1]["role"] == "assistant"
