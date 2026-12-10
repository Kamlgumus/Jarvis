"""Ajan dongusu: dusun -> arac sec -> calistir -> sonucu geri besle."""
from __future__ import annotations

import json
import time
from typing import Any, Callable

from . import config, memory, tools
from .brain import Brain, BrainError
from .log import get

log = get("agent")


class Agent:
    def __init__(self, cfg: dict[str, Any] | None = None) -> None:
        self.cfg = cfg or config.load()
        self.brain = Brain(self.cfg)

    def _system_prompt(self) -> str:
        base = self.cfg.get("agent", {}).get("system_prompt") or ""
        name = self.cfg.get("user", {}).get("name", "Patron")
        catalog = ", ".join(t["name"] for t in tools.TOOL_SCHEMAS)
        return (
            f"{base}\n\nKullanici adi: {name}.\n"
            f"Elindeki araclar: {catalog}.\n"
            "Ariac sonuclarini ozetleyerek kullaniciya net bir cevap ver."
        )

    async def run(
        self,
        user_text: str,
        approved: list[str] | None = None,
        confirm_cb: Callable[[str, dict], bool] | None = None,
    ) -> dict[str, Any]:
        user_text = (user_text or "").strip()
        if not user_text:
            return {"reply": "Sormak istedigin bir sey var mi, Patron?", "actions": [], "provider": "", "model": ""}

        memory.add_turn("user", user_text)
        system = self._system_prompt()
        history = memory.recent(10)
        messages: list[dict[str, Any]] = [{"role": "system", "content": system}]
        for turn in history:
            if turn["role"] in ("user", "assistant") and turn["text"]:
                messages.append({"role": turn["role"], "content": turn["text"]})
        messages.append({"role": "user", "content": user_text})

        approved = approved or []
        executed: list[dict[str, Any]] = []
        max_steps = int(self.cfg.get("agent", {}).get("max_steps", 6))
        reply = ""
        provider = model = ""

        for step in range(max_steps):
            try:
                resp = await self.brain.complete(messages, tools.TOOL_SCHEMAS)
            except BrainError as exc:
                log.error("Beyin hatasi: %s", exc)
                reply = (
                    f"Patron, yapay zeka motoruna ulasamadim ({exc}). "
                    "Ayarlar'dan ucretsiz bir API anahtari ekle veya Ollama'yi baslat."
                )
                break

            provider, model = resp.provider, resp.model
            if not resp.tool_calls:
                reply = resp.text or "Tamam, Patron."
                break

            messages.append(
                {
                    "role": "assistant",
                    "content": resp.text or "",
                    "tool_calls": resp.tool_calls,
                }
            )

            for call in resp.tool_calls:
                fname = call["function"]["name"]
                fargs = call["function"].get("arguments", {}) or {}
                if not isinstance(fargs, dict):
                    try:
                        fargs = json.loads(fargs)
                    except Exception:
                        fargs = {}

                allowed = fname in approved
                if fname in tools.CONFIRM_REQUIRED and not allowed:
                    if confirm_cb is not None:
                        allowed = bool(confirm_cb(fname, fargs))
                    else:
                        allowed = False

                result = tools.run_tool(fname, fargs, approved=allowed)
                executed.append(
                    {
                        "tool": fname,
                        "args": fargs,
                        "ok": bool(result.get("ok")),
                        "result": result.get("result", ""),
                        "requires_confirm": bool(result.get("requires_confirm")),
                        "ts": time.time(),
                    }
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.get("id", "call_0"),
                        "name": fname,
                        "content": json.dumps(
                            {"ok": result.get("ok"), "result": result.get("result", "")},
                            ensure_ascii=False,
                        ),
                    }
                )
        else:
            reply = reply or "Gorevi tamamladim, Patron."

        if not reply and executed:
            summary = "; ".join(
                f"{a['tool']}: {str(a['result'])[:120]}" for a in executed if a["ok"]
            )
            reply = summary or "Islem tamamlandi."

        reply = reply.strip()
        memory.add_turn("assistant", reply)
        return {
            "reply": reply,
            "actions": executed,
            "provider": provider,
            "model": model,
        }
