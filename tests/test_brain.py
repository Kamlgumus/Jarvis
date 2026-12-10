"""Beyin saglayicilarinin istek/cevap ayristirmasi."""
from __future__ import annotations

import json

import httpx
import pytest

from jarvis import brain as brain_mod
from jarvis.brain import Brain


def _patch_client(monkeypatch, handler):
    real = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real(*args, **kwargs)

    monkeypatch.setattr(brain_mod.httpx, "AsyncClient", factory)


@pytest.mark.anyio
async def test_gemini_parses_function_call(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        body = json.loads(request.content)
        seen["body"] = body
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "Not aliyorum."},
                                {"functionCall": {"name": "open_app", "args": {"name": "chrome"}}},
                            ]
                        }
                    }
                ]
            },
        )

    _patch_client(monkeypatch, handler)
    resp = await Brain().complete(
        [{"role": "user", "content": "chrome ac"}],
        [{"name": "open_app", "description": "ac", "parameters": {"type": "object", "properties": {}}}],
    )
    assert resp.provider == "gemini"
    assert resp.text == "Not aliyorum."
    assert resp.tool_calls[0]["function"]["name"] == "open_app"
    assert resp.tool_calls[0]["function"]["arguments"] == {"name": "chrome"}
    assert "gemini" in seen["url"]
    assert seen["body"]["tools"][0]["functionDeclarations"][0]["name"] == "open_app"


@pytest.mark.anyio
async def test_openrouter_parses_text_and_tools(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    def handler(request):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": "Merhaba Patron",
                            "tool_calls": [
                                {
                                    "id": "c1",
                                    "function": {"name": "weather", "arguments": '{"city": "Izmir"}'},
                                }
                            ],
                        }
                    }
                ]
            },
        )

    _patch_client(monkeypatch, handler)
    resp = await Brain().complete([{"role": "user", "content": "hava"}])
    assert resp.provider == "openrouter"
    assert resp.text == "Merhaba Patron"
    assert resp.tool_calls[0]["function"]["arguments"]["city"] == "Izmir"


@pytest.mark.anyio
async def test_provider_falls_back_to_next(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "bad-key")
    calls = []

    def handler(request):
        calls.append(str(request.url))
        if "googleapis" in str(request.url):
            return httpx.Response(500, text="boom")
        return httpx.Response(200, json={"choices": [{"message": {"content": "yedekten geldi"}}]})

    _patch_client(monkeypatch, handler)
    monkeypatch.setenv("OPENROUTER_API_KEY", "ok-key")
    resp = await Brain().complete([{"role": "user", "content": "merhaba"}])
    assert resp.provider == "openrouter"
    assert resp.text == "yedekten geldi"
    assert len(calls) >= 2
