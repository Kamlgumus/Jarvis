"""Ajan dongusu: arac secme, calistirma ve cevap uretme."""
from __future__ import annotations

from jarvis import agent as agent_mod
from jarvis.agent import Agent
from jarvis.brain import LLMResponse


class FakeBrain:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    async def complete(self, messages, tools=None, provider=None):
        self.calls.append(messages)
        return self.responses.pop(0)


def test_agent_runs_tool_then_answers(monkeypatch):
    fake = FakeBrain(
        [
            LLMResponse(
                text="",
                tool_calls=[
                    {"id": "1", "type": "function",
                     "function": {"name": "system_info", "arguments": {}}}
                ],
                provider="test",
            ),
            LLMResponse(text="Sistem saglam, Patron.", provider="test"),
        ]
    )
    ag = Agent()
    monkeypatch.setattr(ag, "brain", fake)
    result = __import__("asyncio").run(ag.run("sistem durumu"))
    assert result["reply"] == "Sistem saglam, Patron."
    assert result["actions"][0]["tool"] == "system_info"
    assert result["actions"][0]["ok"] is True


def test_agent_blocks_unapproved_destructive_tool(monkeypatch):
    fake = FakeBrain(
        [
            LLMResponse(
                text="",
                tool_calls=[
                    {"id": "1", "type": "function",
                     "function": {"name": "delete_file", "arguments": {"path": "/etc/passwd"}}}
                ],
                provider="test",
            ),
            LLMResponse(text="Silmedim, once onay istiyorum.", provider="test"),
        ]
    )
    ag = Agent()
    monkeypatch.setattr(ag, "brain", fake)
    result = __import__("asyncio").run(ag.run("dosyayi sil"))
    assert result["actions"][0]["requires_confirm"] is True
    assert result["actions"][0]["ok"] is False


def test_agent_uses_approved_tool(monkeypatch):
    fake = FakeBrain(
        [
            LLMResponse(
                text="",
                tool_calls=[
                    {"id": "1", "type": "function",
                     "function": {"name": "delete_file", "arguments": {"path": "/tmp/olmayan"}}}
                ],
                provider="test",
            ),
            LLMResponse(text="Islem tamam.", provider="test"),
        ]
    )
    ag = Agent()
    monkeypatch.setattr(ag, "brain", fake)
    result = __import__("asyncio").run(ag.run("sil", approved=["delete_file"]))
    assert result["actions"][0]["requires_confirm"] is False
