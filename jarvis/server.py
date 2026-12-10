"""Yerel API sunucusu: HUD, ajan, ses, ayarlar, LAN baglantisi."""
from __future__ import annotations

import asyncio
import json
import os
import socket
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import brain as brain_mod
from . import config, memory, tools, voice
from .agent import Agent
from .log import get

log = get("server")

UI_DIR = Path(__file__).resolve().parent.parent / "ui"

app = FastAPI(title="Jarvis", version="1.0.0")


def _cfg() -> dict[str, Any]:
    return config.load()


def _authorized(request: Request) -> bool:
    token = (_cfg().get("server", {}) or {}).get("token", "") or ""
    if not token:
        return True
    client = request.client.host if request.client else ""
    if client in ("127.0.0.1", "::1", "localhost"):
        return True
    supplied = request.headers.get("x-jarvis-token") or request.query_params.get("token", "")
    return supplied == token


@app.middleware("http")
async def token_guard(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.url.path not in (
        "/api/status",
        "/api/providers",
    ):
        if not _authorized(request):
            return JSONResponse({"error": "Yetkisiz erisim. Baglanti kodu gerekli."}, status_code=401)
    return await call_next(request)


# ------------------------------------------------------------------- arayuz
# Statik dosyalar (ui/) en sonda "/" altina mount edilir; API rotalari onceliklidir.


@app.get("/")
async def index():
    page = UI_DIR / "index.html"
    if not page.exists():
        return JSONResponse({"error": "Arayuz dosyalari bulunamadi"}, status_code=500)
    return FileResponse(page)


@app.get("/favicon.ico")
async def favicon():
    icon = UI_DIR / "assets" / "favicon.ico"
    if icon.exists():
        return FileResponse(icon)
    return Response(status_code=204)


# ------------------------------------------------------------------- durum
@app.get("/api/status")
async def status():
    cfg = _cfg()
    providers = await brain_mod.health()
    lan = _lan_addresses()
    return {
        "app": "Jarvis",
        "version": "1.0.0",
        "provider": cfg.get("provider"),
        "model": cfg.get("models", {}).get(cfg.get("provider")),
        "providers": providers,
        "voice": voice.active_profile(),
        "voices": voice.list_profiles(),
        "lan": lan,
        "server": cfg.get("server", {}),
        "tools": len(tools.TOOL_SCHEMAS),
    }


def _lan_addresses() -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        out.append({"ip": ip, "url": f"http://{ip}:{_cfg().get('server', {}).get('port', 8765)}"})
    except Exception:
        pass
    return out


@app.get("/api/providers")
async def providers():
    return {"providers": await brain_mod.health(), "models": brain_mod.PROVIDERS}


@app.get("/api/tools")
async def tool_list():
    return {"tools": tools.list_tools()}


@app.get("/api/system")
async def system():
    from . import actions

    return actions.system_info()


# ------------------------------------------------------------------- sohbet
@app.post("/api/chat")
async def chat(payload: dict[str, Any]):
    text = str(payload.get("text", "")).strip()
    approved = payload.get("approved") or []
    agent = Agent(_cfg())
    result = await agent.run(text, approved=approved)
    return result


@app.post("/api/act")
async def act(payload: dict[str, Any]):
    name = str(payload.get("tool", ""))
    args = payload.get("args") or {}
    approved = bool(payload.get("approved"))
    return tools.run_tool(name, args, approved=approved)


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            raw = await ws.receive_text()
            try:
                payload = json.loads(raw)
            except Exception:
                payload = {"text": raw}
            text = str(payload.get("text", "")).strip()
            if not text:
                continue
            await ws.send_json({"type": "status", "text": "Dusunuyorum..."})
            agent = Agent(_cfg())
            result = await agent.run(text, approved=payload.get("approved") or [])
            # kelime kelime yazdir: telefon ve masaustu ayni hissi verir
            words = result["reply"].split(" ")
            buffer = ""
            for word in words:
                buffer = (buffer + " " + word).strip()
                await ws.send_json({"type": "delta", "text": buffer})
                await asyncio.sleep(0.02)
            await ws.send_json(
                {
                    "type": "done",
                    "reply": result["reply"],
                    "actions": result["actions"],
                    "provider": result["provider"],
                    "model": result["model"],
                }
            )
    except WebSocketDisconnect:
        return
    except Exception as exc:  # pragma: no cover
        log.warning("Websocket hatasi: %s", exc)


# ------------------------------------------------------------------- ses
@app.post("/api/tts")
async def tts(payload: dict[str, Any]):
    text = str(payload.get("text", "")).strip()
    profile = payload.get("profile")
    speaker = voice.Speaker(profile or voice.active_profile())
    result = await speaker.synthesize(text)
    if result.get("ok"):
        result["url"] = f"/api/audio/{Path(result['path']).name}"
    return result


@app.get("/api/audio/{name}")
async def audio(name: str):
    path = config.CACHE_DIR / name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Dosya yok")
    media = "audio/wav" if path.suffix.lower() == ".wav" else "audio/mpeg"
    return FileResponse(path, media_type=media)


@app.post("/api/stt")
async def stt(file: UploadFile = File(...)):
    config.ensure_dirs()
    target = config.CACHE_DIR / f"mic_{int(asyncio.get_event_loop().time() * 1000)}.wav"
    data = await file.read()
    target.write_bytes(data)
    try:
        text = voice.transcribe(target)
        return {"ok": True, "text": text}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


@app.get("/api/voice/profiles")
async def voice_profiles():
    return {"profiles": voice.list_profiles(), "active": voice.active_profile()}


@app.post("/api/voice/profile")
async def save_voice_profile(payload: dict[str, Any]):
    profile = payload.get("profile") or {}
    saved = voice.save_profile(profile)
    cfg = config.load()
    if saved.get("name") == cfg.get("tts", {}).get("profile"):
        config.set_value("tts", {**cfg.get("tts", {}), **{k: v for k, v in saved.items() if k != "name"}})
    return {"ok": True, "profile": saved}


@app.post("/api/voice/preview")
async def preview_voice(payload: dict[str, Any]):
    text = str(payload.get("text", "Patron, Jarvis hazir. Emrinize amadeyim."))
    profile = payload.get("profile") or voice.active_profile()
    saved = voice.save_profile({**voice.active_profile(), **profile, "name": "preview-temp"})
    result = await voice.Speaker(saved).synthesize(text)
    if result.get("ok"):
        result["url"] = f"/api/audio/{Path(result['path']).name}"
    return result


# ------------------------------------------------------------------- ayarlar
@app.get("/api/settings")
async def get_settings():
    cfg = _cfg()
    masked = dict(cfg)
    keys = dict(masked.get("api_keys", {}))
    masked["api_keys"] = {k: ("*" * 6 + v[-4:] if v else "") for k, v in keys.items()}
    masked["api_keys_raw"] = {k: bool(v) for k, v in keys.items()}
    return masked


@app.post("/api/settings")
async def post_settings(payload: dict[str, Any]):
    patch = dict(payload or {})
    if "api_keys" in patch:
        current = _cfg().get("api_keys", {}) or {}
        new_keys = {}
        for name, value in (patch.get("api_keys") or {}).items():
            if isinstance(value, str) and value.startswith("*"):
                new_keys[name] = current.get(name, "")
            else:
                new_keys[name] = value
        patch["api_keys"] = new_keys
    cfg = config.update(patch)
    masked = dict(cfg)
    masked["api_keys"] = {k: ("*" * 6 + v[-4:] if v else "") for k, v in (cfg.get("api_keys") or {}).items()}
    return masked


@app.post("/api/memory")
async def add_memory(payload: dict[str, Any]):
    text = str(payload.get("text", "")).strip()
    if not text:
        return {"ok": False}
    memory.remember(text)
    return {"ok": True, "notes": memory.recall("")}


@app.get("/api/memory")
async def list_memory():
    return {"notes": memory.recall("")}


def run(host: str | None = None, port: int | None = None) -> None:
    import uvicorn

    cfg = _cfg()
    server_cfg = cfg.get("server", {}) or {}
    bind_host = host or server_cfg.get("host", "127.0.0.1")
    if server_cfg.get("allow_lan", True) and bind_host == "127.0.0.1":
        bind_host = "0.0.0.0"
    bind_port = int(port or server_cfg.get("port", 8765))
    log.info("Jarvis sunucusu %s:%s adresinde", bind_host, bind_port)
    uvicorn.run(app, host=bind_host, port=bind_port, log_level="warning")


if UI_DIR.exists():
    # Arayuz dosyalari (index.html, styles.css, app.js, brain.js) kok dizinden servis edilir.
    # Bu sayede ayni klasor Capacitor'in www/ dizinine kopyalanip Android'de de calisir.
    app.mount("/", StaticFiles(directory=str(UI_DIR), html=True), name="ui")
