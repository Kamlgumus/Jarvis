"""Arac katalogu: LLM'in cagirabilecegi butun yetenekler."""
from __future__ import annotations

from typing import Any, Callable

from . import actions, config, memory
from .log import get

log = get("tools")


def _schema(name: str, description: str, properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": required or [],
        },
    }


STR = {"type": "string"}
INT = {"type": "integer"}
NUM = {"type": "number"}
BOOL = {"type": "boolean"}


TOOL_SCHEMAS: list[dict[str, Any]] = [
    _schema("open_app", "Bilgisayardaki bir uygulamayi acar (notepad, chrome, spotify, word...).", {
        "name": {"type": "string", "description": "Uygulama adi, orn: 'chrome', 'notepad', 'spotify'"}}, ["name"]),
    _schema("open_url", "Bir web adresini tarayicida acar.", {"url": STR}, ["url"]),
    _schema("web_search", "Web'de arama yapar ve sonuclari ozetler.", {
        "query": STR, "engine": {"type": "string", "enum": ["duckduckgo", "youtube"]}}, ["query"]),
    _schema("read_page", "Bir web sayfasinin metnini okur.", {"url": STR}, ["url"]),
    _schema("wiki_search", "Wikipedia'da arama yapar.", {"query": STR, "lang": {"type": "string"}}, ["query"]),
    _schema("weather", "Bir sehrin hava durumunu getirir.", {"city": STR}, ["city"]),
    _schema("news", "Guncel haber basliklarini getirir.", {"topic": STR, "limit": INT}, ["topic"]),
    _schema("translate", "Metni cevirir.", {"text": STR, "target": {"type": "string", "description": "ornek: en, de, fr"}}, ["text", "target"]),
    _schema("type_text", "Klavyeden bir metin yazar (aktif pencereye).", {"text": STR}, ["text"]),
    _schema("press_keys", "Tuslara basar, orn: 'ctrl+c', 'enter', 'alt+tab'.", {"keys": STR}, ["keys"]),
    _schema("screenshot", "Ekran goruntusunu alir ve dosya yolunu dondurur.", {}),
    _schema("volume", "Ses seviyesini degistirir.", {"action": {"type": "string", "enum": ["up", "down", "mute", "toggle"]}}, ["action"]),
    _schema("media", "Muzik/video oynatmayi kontrol eder.", {"action": {"type": "string", "enum": ["play_pause", "next", "prev"]}}, ["action"]),
    _schema("lock_screen", "Ekrani kilitler.", {}),
    _schema("sleep_system", "Bilgisayari uyku moduna alir.", {}),
    _schema("power", "Bilgisayari kapatir veya yeniden baslatir (60 sn geri sayim).", {
        "action": {"type": "string", "enum": ["shutdown", "restart"]}}, ["action"]),
    _schema("system_info", "Isletim sistemi, CPU, RAM, disk ve batarya bilgisi.", {}),
    _schema("list_dir", "Bir klasordeki dosyalari listeler.", {"path": STR}, ["path"]),
    _schema("search_files", "Diskte dosya arar.", {"pattern": STR, "root": STR}, ["pattern", "root"]),
    _schema("read_file", "Dosya icerigini okur.", {"path": STR}, ["path"]),
    _schema("write_file", "Dosyaya yazar (var olan dosyayi uzerine yazar).", {"path": STR, "content": STR}, ["path", "content"]),
    _schema("create_dir", "Klasor olusturur.", {"path": STR}, ["path"]),
    _schema("delete_file", "Dosya veya klasoru siler (onay gerekir).", {"path": STR}, ["path"]),
    _schema("clipboard", "Panoyu okur veya yazar.", {"action": {"type": "string", "enum": ["get", "set"]}, "text": STR}, ["action"]),
    _schema("set_timer", "Geri sayim turu kurar ve bitince sesli uyarir.", {
        "seconds": INT, "label": {"type": "string"}}, ["seconds"]),
    _schema("notes", "Not kaydeder veya notlarda arar.", {
        "action": {"type": "string", "enum": ["remember", "recall"]},
        "text": STR, "query": STR}, ["action"]),
    _schema("run_shell", "Kabuk komutu calistirir (onay gerekir).", {"command": STR}, ["command"]),
]

# Tehlikeli araclar: kullanici onayı ister
CONFIRM_REQUIRED = {"delete_file", "run_shell", "power"}


def _dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
    a = args or {}
    table: dict[str, Callable[[], dict[str, Any]]] = {
        "open_app": lambda: actions.open_app(a.get("name", "")),
        "open_url": lambda: actions.open_url(a.get("url", "")),
        "web_search": lambda: actions.web_search(a.get("query", ""), a.get("engine", "duckduckgo")),
        "read_page": lambda: actions.fetch_page(a.get("url", "")),
        "wiki_search": lambda: actions.wiki_search(a.get("query", ""), a.get("lang", "tr")),
        "weather": lambda: actions.weather(a.get("city", "")),
        "news": lambda: actions.news(a.get("topic", "turkiye"), int(a.get("limit", 6))),
        "translate": lambda: actions.translate(a.get("text", ""), a.get("target", "en")),
        "type_text": lambda: actions.type_text(a.get("text", "")),
        "press_keys": lambda: actions.press_keys(a.get("keys", "")),
        "screenshot": actions.screenshot,
        "volume": lambda: actions.volume(a.get("action", "up")),
        "media": lambda: actions.media(a.get("action", "play_pause")),
        "lock_screen": actions.lock_screen,
        "sleep_system": actions.sleep_system,
        "power": lambda: actions.power(a.get("action", "shutdown")),
        "system_info": actions.system_info,
        "list_dir": lambda: actions.list_dir(a.get("path", ".")),
        "search_files": lambda: actions.search_files(a.get("pattern", ""), a.get("root", ".")),
        "read_file": lambda: actions.read_file(a.get("path", "")),
        "write_file": lambda: actions.write_file(a.get("path", ""), a.get("content", "")),
        "create_dir": lambda: actions.create_dir(a.get("path", "")),
        "delete_file": lambda: actions.delete_file(a.get("path", "")),
        "clipboard": lambda: actions.clipboard(a.get("action", "get"), a.get("text", "")),
        "set_timer": lambda: actions.set_timer(int(a.get("seconds", 60)), a.get("label", "")),
        "notes": lambda: actions.notes(a.get("action", "remember"), a.get("text", ""), a.get("query", "")),
        "run_shell": lambda: actions.run_shell(a.get("command", "")),
    }
    fn = table.get(name)
    if not fn:
        return {"ok": False, "result": f"Bilinmeyen arac: {name}"}
    try:
        return fn()
    except Exception as exc:
        log.exception("Arac hatasi: %s", name)
        return {"ok": False, "result": f"Arac hatasi ({name}): {exc}"}


def run_tool(name: str, args: dict[str, Any], approved: bool = False) -> dict[str, Any]:
    if name in CONFIRM_REQUIRED and not approved:
        return {
            "ok": False,
            "requires_confirm": True,
            "result": f"'{name}' araci onay gerektiriyor.",
            "tool": name,
            "args": args or {},
        }
    result = _dispatch(name, args or {})
    result.setdefault("tool", name)
    result.setdefault("args", args or {})
    return result


def list_tools() -> list[dict[str, Any]]:
    out = []
    for schema in TOOL_SCHEMAS:
        out.append(
            {
                "name": schema["name"],
                "description": schema["description"],
                "requires_confirm": schema["name"] in CONFIRM_REQUIRED,
                "parameters": schema["parameters"],
            }
        )
    return out
