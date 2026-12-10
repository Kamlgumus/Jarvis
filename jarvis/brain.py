"""Beyin katmani: ucretsiz bulut + yerel saglayicilar, otomatik yedek zinciri."""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Iterable

import httpx

from . import config
from .log import get

log = get("brain")

PROVIDER_ORDER = ["gemini", "openrouter", "groq", "ollama", "lmstudio"]

PROVIDERS: dict[str, dict[str, Any]] = {
    "gemini": {
        "label": "Google Gemini",
        "requires_key": True,
        "free_note": "Google AI Studio anahtari, ucretsiz katman",
        "url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "models": [
            "gemini-2.5-flash",
            "gemini-2.5-flash-lite",
            "gemini-2.0-flash",
            "gemini-1.5-flash",
        ],
    },
    "openrouter": {
        "label": "OpenRouter",
        "requires_key": True,
        "free_note": "':free' modelleri tamamen ucretsiz",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "models": [
            "meta-llama/llama-3.3-70b-instruct:free",
            "google/gemini-2.0-flash-exp:free",
            "deepseek/deepseek-chat-v3-0324:free",
            "openai/gpt-oss-120b:free",
            "qwen/qwen-2.5-72b-instruct:free",
            "google/gemma-3-27b-it:free",
        ],
    },
    "groq": {
        "label": "Groq",
        "requires_key": True,
        "free_note": "Ucretsiz katman, cok hizli",
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "models": [
            "llama-3.3-70b-versatile",
            "openai/gpt-oss-20b",
            "llama-3.1-8b-instant",
            "qwen/qwen3-32b",
        ],
    },
    "ollama": {
        "label": "Ollama (yerel)",
        "requires_key": False,
        "free_note": "Tamamen cevrimdisi; zayif PC'de 1-3B model",
        "url": "http://127.0.0.1:11434/api/chat",
        "models": ["llama3.2:3b", "llama3.2:1b", "qwen2.5:1.5b", "gemma3:1b", "phi3:mini"],
    },
    "lmstudio": {
        "label": "LM Studio (yerel)",
        "requires_key": False,
        "free_note": "Yerel OpenAI uyumlu sunucu",
        "url": "http://127.0.0.1:1234/v1/chat/completions",
        "models": ["local-model"],
    },
}


class BrainError(RuntimeError):
    pass


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    provider: str = ""
    model: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "tool_calls": self.tool_calls,
            "provider": self.provider,
            "model": self.model,
        }


def _key_for(provider: str) -> str:
    cfg = config.load()
    keys = cfg.get("api_keys", {}) or {}
    return (keys.get(provider) or "").strip() or config.safe_env(f"{provider.upper()}_API_KEY")


def _model_for(provider: str) -> str:
    cfg = config.load()
    return (cfg.get("models", {}) or {}).get(provider) or PROVIDERS[provider]["models"][0]


def _messages_to_gemini(messages: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    system = ""
    contents: list[dict[str, Any]] = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "system":
            system = content if isinstance(content, str) else str(content)
            continue
        if role == "tool":
            contents.append(
                {"role": "user", "parts": [{"text": f"Ariac sonucu: {content}"}]}
            )
            continue
        if role == "assistant" and msg.get("tool_calls"):
            calls = ", ".join(
                f"{tc['function']['name']}({json.dumps(tc['function'].get('arguments', {}), ensure_ascii=False)})"
                for tc in msg["tool_calls"]
            )
            contents.append({"role": "model", "parts": [{"text": f"Ariac cagrisi: {calls}"}]})
            continue
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False)
        contents.append({"role": "model" if role == "assistant" else "user", "parts": [{"text": content}]})
    return system, contents


class Brain:
    """Coklu saglayici beyin. Hata durumunda siradaki saglayiciya gecer."""

    def __init__(self, cfg: dict[str, Any] | None = None) -> None:
        self.cfg = cfg or config.load()

    # ------------------------------------------------------------------ public
    async def complete(
        self,
        messages: list[dict[str, Any]],
        tools: Iterable[dict[str, Any]] | None = None,
        provider: str | None = None,
    ) -> LLMResponse:
        order = self._order(provider)
        tool_list = list(tools or [])
        last_error: Exception | None = None
        for name in order:
            try:
                return await self._dispatch(name, messages, tool_list)
            except BrainError as exc:
                last_error = exc
                log.warning("beyin %s basarisiz: %s", name, exc)
            except Exception as exc:  # pragma: no cover - ağ hatası vb.
                last_error = exc
                log.warning("beyin %s istisna: %s", name, exc)
        raise BrainError(f"Tum saglayicilar basarisiz: {last_error}")

    def _order(self, preferred: str | None) -> list[str]:
        primary = preferred or self.cfg.get("provider") or "gemini"
        chain = [primary] + [p for p in PROVIDER_ORDER if p != primary]
        # anahtari olmayan bulut saglayicilarini at, yerelleri sona birak
        ready = []
        for p in chain:
            if PROVIDERS[p]["requires_key"] and not _key_for(p):
                continue
            ready.append(p)
        return ready or ["ollama"]

    async def _dispatch(
        self,
        provider: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        if provider == "gemini":
            return await self._gemini(messages, tools)
        if provider == "openrouter":
            return await self._openai_compat(
                provider, "https://openrouter.ai/api/v1/chat/completions", messages, tools
            )
        if provider == "groq":
            return await self._openai_compat(
                provider, "https://api.groq.com/openai/v1/chat/completions", messages, tools
            )
        if provider == "ollama":
            return await self._ollama(messages, tools)
        if provider == "lmstudio":
            return await self._openai_compat(
                provider, "http://127.0.0.1:1234/v1/chat/completions", messages, tools
            )
        raise BrainError(f"Bilinmeyen saglayici: {provider}")

    # --------------------------------------------------------------- providers
    async def _gemini(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMResponse:
        model = _model_for("gemini")
        key = _key_for("gemini")
        if not key:
            raise BrainError("Gemini API anahtari yok")
        system, contents = _messages_to_gemini(messages)
        body: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {"temperature": 0.6, "topP": 0.95},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if tools:
            body["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": t["name"],
                            "description": t.get("description", ""),
                            "parameters": t.get("parameters", {"type": "object", "properties": {}}),
                        }
                        for t in tools
                    ]
                }
            ]
        if not self.cfg.get("agent", {}).get("reasoning", False) and "2.5" in model:
            body["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}

        url = PROVIDERS["gemini"]["url"].format(model=model)
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=15.0)) as client:
            resp = await client.post(url, params={"key": key}, json=body)
        if resp.status_code >= 400:
            raise BrainError(f"Gemini HTTP {resp.status_code}: {resp.text[:220]}")
        data = resp.json()
        parts = (
            data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            if data.get("candidates")
            else []
        )
        text_parts, tool_calls = [], []
        for part in parts:
            if "text" in part:
                text_parts.append(part["text"])
            fc = part.get("functionCall")
            if fc:
                tool_calls.append(
                    {
                        "id": fc.get("id", f"call_{len(tool_calls)}"),
                        "type": "function",
                        "function": {
                            "name": fc.get("name", ""),
                            "arguments": fc.get("args", {}) or {},
                        },
                    }
                )
        return LLMResponse(
            text="".join(text_parts).strip(),
            tool_calls=tool_calls,
            provider="gemini",
            model=model,
            raw=data,
        )

    async def _openai_compat(
        self,
        provider: str,
        url: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> LLMResponse:
        model = _model_for(provider)
        payload_messages = self._normalize_messages(messages)
        body: dict[str, Any] = {
            "model": model,
            "messages": payload_messages,
            "temperature": 0.6,
            "stream": False,
        }
        if tools:
            body["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t["name"],
                        "description": t.get("description", ""),
                        "parameters": t.get("parameters", {"type": "object", "properties": {}}),
                    },
                }
                for t in tools
            ]
            body["tool_choice"] = "auto"
        headers = {"Content-Type": "application/json"}
        key = _key_for(provider)
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if provider == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/jarvis-ai/jarvis"
            headers["X-Title"] = "Jarvis"
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=15.0)) as client:
            resp = await client.post(url, headers=headers, json=body)
        if resp.status_code >= 400:
            raise BrainError(f"{provider} HTTP {resp.status_code}: {resp.text[:220]}")
        data = resp.json()
        choices = data.get("choices") or []
        message = (choices[0].get("message") if choices else {}) or {}
        tool_calls = []
        for tc in message.get("tool_calls") or []:
            fn = tc.get("function") or {}
            args = fn.get("arguments")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {"raw": args}
            tool_calls.append(
                {
                    "id": tc.get("id", f"call_{len(tool_calls)}"),
                    "type": "function",
                    "function": {"name": fn.get("name", ""), "arguments": args or {}},
                }
            )
        return LLMResponse(
            text=(message.get("content") or "").strip(),
            tool_calls=tool_calls,
            provider=provider,
            model=model,
            raw=data,
        )

    async def _ollama(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMResponse:
        model = _model_for("ollama")
        body: dict[str, Any] = {
            "model": model,
            "messages": self._normalize_messages(messages),
            "stream": False,
        }
        if tools:
            body["tools"] = tools
        async with httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=5.0)) as client:
            resp = await client.post(PROVIDERS["ollama"]["url"], json=body)
        if resp.status_code >= 400:
            raise BrainError(f"Ollama HTTP {resp.status_code}: {resp.text[:220]}")
        data = resp.json()
        message = data.get("message") or {}
        tool_calls = []
        for tc in message.get("tool_calls") or []:
            fn = tc.get("function") or {}
            tool_calls.append(
                {
                    "id": f"call_{len(tool_calls)}",
                    "type": "function",
                    "function": {"name": fn.get("name", ""), "arguments": fn.get("arguments", {}) or {}},
                }
            )
        return LLMResponse(
            text=(message.get("content") or "").strip(),
            tool_calls=tool_calls,
            provider="ollama",
            model=model,
            raw=data,
        )

    def _normalize_messages(self, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "tool":
                out.append(
                    {
                        "role": "tool",
                        "tool_call_id": msg.get("tool_call_id", "call_0"),
                        "content": content if isinstance(content, str) else json.dumps(content, ensure_ascii=False),
                    }
                )
                continue
            if role == "assistant" and msg.get("tool_calls"):
                out.append(
                    {
                        "role": "assistant",
                        "content": content or "",
                        "tool_calls": [
                            {
                                "id": tc.get("id", "call_0"),
                                "type": "function",
                                "function": {
                                    "name": tc["function"]["name"],
                                    "arguments": json.dumps(tc["function"].get("arguments", {}), ensure_ascii=False),
                                },
                            }
                            for tc in msg["tool_calls"]
                        ],
                    }
                )
                continue
            if not isinstance(content, str):
                content = json.dumps(content, ensure_ascii=False)
            out.append({"role": role, "content": content})
        return out


async def fetch_free_models(provider: str) -> list[str]:
    """OpenRouter ucretsiz model listesini canli cek (anahtar gerekmez)."""
    if provider != "openrouter":
        return PROVIDERS[provider]["models"]
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get("https://openrouter.ai/api/v1/models")
        data = resp.json()
        models = [
            m["id"]
            for m in data.get("data", [])
            if str(m.get("id", "")).endswith(":free")
        ]
        return sorted(models) or PROVIDERS["openrouter"]["models"]
    except Exception:
        return PROVIDERS["openrouter"]["models"]


async def health() -> list[dict[str, Any]]:
    out = []
    for name, meta in PROVIDERS.items():
        key = _key_for(name)
        alive = True
        detail = ""
        if name in ("ollama", "lmstudio"):
            url = PROVIDERS[name]["url"].replace("/api/chat", "").replace("/v1/chat/completions", "")
            try:
                async with httpx.AsyncClient(timeout=2.5) as client:
                    resp = await client.get(url + "/api/tags" if name == "ollama" else url + "/models")
                alive = resp.status_code < 500
            except Exception:
                alive = False
                detail = "calismiyor"
        out.append(
            {
                "id": name,
                "label": meta["label"],
                "requires_key": meta["requires_key"],
                "has_key": bool(key),
                "online": alive,
                "note": meta["free_note"],
                "models": meta["models"],
            }
        )
    return out


def sync_complete(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> LLMResponse:
    return asyncio.run(Brain().complete(messages, tools))
