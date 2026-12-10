"""Islem sistemi aksiyonlari: Windows / Linux / macOS uyumlu."""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

from . import config, memory
from .log import get

log = get("actions")

IS_WINDOWS = os.name == "nt"
IS_MAC = platform.system() == "Darwin"
OS_NAME = platform.system()

APP_ALIASES: dict[str, list[str]] = {
    "notepad": ["notepad.exe"],
    "not defteri": ["notepad.exe"],
    "hesap makinesi": ["calc.exe"],
    "calculator": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "explorer": ["explorer.exe"],
    "dosya gezgini": ["explorer.exe"],
    "cmd": ["cmd.exe"],
    "komut istemi": ["cmd.exe"],
    "powershell": ["powershell.exe"],
    "terminal": ["WindowsTerminal.exe", "wt.exe"],
    "krom": ["chrome.exe"],
    "chrome": ["chrome.exe"],
    "google": ["chrome.exe"],
    "edge": ["msedge.exe"],
    "brave": ["brave.exe"],
    "firefox": ["firefox.exe"],
    "word": ["winword.exe"],
    "excel": ["excel.exe"],
    "powerpoint": ["powerpoint.exe"],
    "outlook": ["outlook.exe"],
    "spotify": ["Spotify.exe"],
    "discord": ["Discord.exe"],
    "telegram": ["Telegram.exe"],
    "vscode": ["Code.exe"],
    "visual studio code": ["Code.exe"],
    "fotosyalar": ["Microsoft.Windows.Photos_8wekyb3d8bbwe!App"],
    "ayarlar": ["ms-settings:"],
    "masaustu": ["explorer.exe"],
    "task manager": ["taskmgr.exe"],
    "gorev yoneticisi": ["taskmgr.exe"],
}

SEARCH_DIRS = [
    r"C:Program Files",
    r"C:Program Files (x86)",
    os.path.expandvars(r"%LOCALAPPDATA%Programs"),
    os.path.expandvars(r"%LOCALAPPDATA%"),
    os.path.expandvars(r"%PROGRAMFILES%"),
    os.path.expandvars(r"%PROGRAMFILES(X86)%"),
]


def _ok(msg: str, **extra: Any) -> dict[str, Any]:
    return {"ok": True, "result": msg, **extra}


def _err(msg: str, **extra: Any) -> dict[str, Any]:
    return {"ok": False, "result": msg, **extra}


# ------------------------------------------------------------------ windows tuşlar
VK = {
    "ctrl": 0x11, "control": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B,
    "enter": 0x0D, "return": 0x0D, "tab": 0x09, "esc": 0x1B, "escape": 0x1B,
    "space": 0x20, "backspace": 0x08, "delete": 0x2E, "home": 0x24, "end": 0x23,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "f5": 0x74, "f11": 0x7A,
    "volumeup": 0xAF, "volup": 0xAF, "volumedown": 0xAE, "voldown": 0xAE,
    "volumemute": 0xAD, "mute": 0xAD,
    "playpause": 0xB3, "play": 0xB3, "next": 0xB0, "prev": 0xB1,
}


def _win_send_text(text: str) -> bool:
    if not IS_WINDOWS:
        return False
    try:
        import ctypes
        import ctypes.wintypes as wt

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD),
                        ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                        ("dwExtraInfo", ctypes.POINTER(wt.ULONG))]

        class INPUT(ctypes.Structure):
            class _U(ctypes.Union):
                _fields_ = [("ki", KEYBDINPUT), ("padding", ctypes.c_byte * 24)]
            _anonymous_ = ("u",)
            _fields_ = [("type", wt.DWORD), ("u", _U)]

        user32 = ctypes.windll.user32
        user32.SendInput.argtypes = (wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
        for ch in text:
            for flags in (0x0004, 0x0006):  # unicode down / up
                inp = INPUT(type=1)
                inp.ki = KEYBDINPUT(0, ord(ch), flags, 0, None)
                user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        return True
    except Exception as exc:
        log.warning("SendInput hatasi: %s", exc)
        return False


def _win_key(vk: int, up: bool = False) -> bool:
    if not IS_WINDOWS:
        return False
    try:
        import ctypes
        import ctypes.wintypes as wt

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD),
                        ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                        ("dwExtraInfo", ctypes.POINTER(wt.ULONG))]

        class INPUT(ctypes.Structure):
            class _U(ctypes.Union):
                _fields_ = [("ki", KEYBDINPUT), ("padding", ctypes.c_byte * 24)]
            _anonymous_ = ("u",)
            _fields_ = [("type", wt.DWORD), ("u", _U)]

        user32 = ctypes.windll.user32
        inp = INPUT(type=1)
        inp.ki = KEYBDINPUT(vk, 0, 0x0002 if up else 0, 0, None)
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        return True
    except Exception:
        return False


def _hotkey_windows(keys: list[str]) -> bool:
    codes = [VK.get(k.lower()) for k in keys]
    if any(c is None for c in codes):
        return False
    for c in codes:
        _win_key(c)
    for c in reversed(codes):
        _win_key(c, up=True)
    return True


def _pyautogui():
    try:
        import pyautogui  # type: ignore

        pyautogui.FAILSAFE = False
        return pyautogui
    except Exception:
        return None


# ---------------------------------------------------------------- uygulama acma
def _find_exe(name: str) -> str | None:
    if IS_WINDOWS:
        base = name.lower()
        for folder in SEARCH_DIRS:
            if not folder or not Path(folder).exists():
                continue
            for cand in Path(folder).rglob(name):
                if cand.is_file():
                    return str(cand)
            for cand in Path(folder).rglob(base):
                if cand.is_file() and cand.suffix.lower() == ".exe":
                    return str(cand)
    else:
        found = shutil.which(name)
        if found:
            return found
        for folder in ("/Applications", "/usr/share/applications", "/usr/local/bin"):
            p = Path(folder)
            if p.exists():
                for cand in p.rglob(name):
                    if cand.is_file():
                        return str(cand)
    return None


def open_app(name: str) -> dict[str, Any]:
    raw = (name or "").strip()
    if not raw:
        return _err("Hangi uygulama?")
    key = raw.lower()
    targets = APP_ALIASES.get(key, [raw])

    if IS_WINDOWS and key in ("ayarlar", "settings"):
        subprocess.Popen(["explorer.exe", "ms-settings:"], shell=False)
        return _ok(f"Ayarlar acildi.")
    if IS_MAC and not targets[0].endswith(".app"):
        target = f"/Applications/{raw}.app"
        if Path(target).exists():
            subprocess.Popen(["open", target])
            return _ok(f"{raw} acildi.")

    for target in targets:
        exe = _find_exe(target)
        if not exe and IS_WINDOWS:
            exe = shutil.which(target) or (target if target.endswith(".exe") and Path(target).exists() else None)
        if exe:
            try:
                if IS_WINDOWS:
                    subprocess.Popen([exe], shell=False)
                elif IS_MAC:
                    subprocess.Popen(["open", exe])
                else:
                    subprocess.Popen([exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return _ok(f"{raw} acildi.")
            except Exception as exc:
                return _err(f"{raw} acilamadi: {exc}")

    if IS_WINDOWS:
        try:
            subprocess.Popen(["cmd", "/c", "start", "", raw], shell=False)
            return _ok(f"{raw} icin sistem komutu gonderildi.")
        except Exception:
            pass
    return _err(f"{raw} bulunamadi.")


def open_url(url: str) -> dict[str, Any]:
    url = (url or "").strip()
    if not url:
        return _err("Bos adres")
    if not url.startswith(("http://", "https://", "file://", "mailto:")):
        url = "https://" + url
    try:
        webbrowser.open(url)
        return _ok(f"{url} acildi.")
    except Exception as exc:
        return _err(f"Adres acilamadi: {exc}")


def web_search(query: str, engine: str = "duckduckgo") -> dict[str, Any]:
    q = (query or "").strip()
    if not q:
        return _err("Bos arama")
    if engine == "youtube":
        return open_url(f"https://www.youtube.com/results?search_query={_q(q)}")
    return open_url(f"https://duckduckgo.com/?q={_q(q)}")


def _q(text: str) -> str:
    from urllib.parse import quote_plus

    return quote_plus(text)


def fetch_page(url: str, max_chars: int = 4000) -> dict[str, Any]:
    """Sayfa metnini ceker (LLM'in 'oku' istegi icin)."""
    try:
        import httpx

        async def _run() -> str:
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as c:
                r = await c.get(url, headers={"User-Agent": "Jarvis/1.0"})
                r.raise_for_status()
                text = re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", " ", r.text, flags=re.S | re.I)
                text = re.sub(r"<[^>]+>", " ", text)
                text = re.sub(r"\s+", " ", text)
                return text.strip()[:max_chars]

        import re

        return _ok(asyncio_run(_run()))
    except Exception as exc:
        return _err(f"Sayfa okunamadi: {exc}")


def asyncio_run(coro):
    import asyncio

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def wiki_search(query: str, lang: str = "tr") -> dict[str, Any]:
    try:
        import httpx

        async def _run() -> dict[str, Any]:
            url = f"https://{lang}.wikipedia.org/w/api.php"
            params = {
                "action": "query", "list": "search", "srsearch": query,
                "format": "json", "srlimit": 5,
            }
            async with httpx.AsyncClient(timeout=15.0) as c:
                r = await c.get(url, params=params)
                data = r.json()
            hits = data.get("query", {}).get("search", [])
            return {
                "ok": True,
                "result": "\n".join(
                    f"- {h.get('title')}: {re.sub('<[^>]+>', '', h.get('snippet', ''))}" for h in hits
                ) or "Sonuc bulunamadi.",
            }

        import re

        return asyncio_run(_run())
    except Exception as exc:
        return _err(f"Wiki hatasi: {exc}")


def weather(city: str) -> dict[str, Any]:
    city = (city or "Istanbul").strip()
    try:
        import httpx

        async def _run() -> str:
            async with httpx.AsyncClient(timeout=15.0) as c:
                r = await c.get(f"https://wttr.in/{_q(city)}?format=j1")
                data = r.json()
            cur = data["current_condition"][0]
            desc = (cur.get("lang_tr") or cur.get("weatherDesc") or [{"value": "-"}])[0]["value"]
            lines = [
                f"{city} icin hava durumu: {desc}, {cur['temp_C']} derece (hissiyat {cur['FeelsLikeC']} derece)",
                f"Ruzgar: {cur['windspeedKmph']} km/sa, Nem: {cur['humidity']}%",
            ]
            if data.get("weather"):
                w0 = data["weather"][0]
                lines.append(
                    "Bugun: min " + str(w0["mintempC"]) + " / max " + str(w0["maxtempC"]) + " derece"
                )
            return "\n".join(lines)

        return _ok(asyncio_run(_run()))
    except Exception as exc:
        return _err(f"Hava durumu alinamadi: {exc}")


def news(topic: str = "turkiye", limit: int = 6) -> dict[str, Any]:
    topic = (topic or "turkiye").strip()
    try:
        import httpx
        import re as _re

        async def _run() -> str:
            url = (
                "https://news.google.com/rss/search?q="
                + _q(topic)
                + "&hl=tr&gl=TR&ceid=TR:tr"
            )
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as c:
                r = await c.get(url)
            titles = _re.findall(r"<title>(.*?)</title>", r.text, flags=re.S)[1 : limit + 1]
            items = [_re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", t).strip() for t in titles]
            return "\n".join(f"- {t}" for t in items) or "Haber bulunamadi."

        return _ok(asyncio_run(_run()))
    except Exception as exc:
        return _err(f"Haberler alinamadi: {exc}")


def translate(text: str, target: str = "en") -> dict[str, Any]:
    try:
        import httpx

        async def _run() -> str:
            async with httpx.AsyncClient(timeout=15.0) as c:
                r = await c.get(
                    "https://api.mymemory.translated.net/get",
                    params={"q": text, "langpair": f"tr|{target}"},
                )
                data = r.json()
            return data.get("responseData", {}).get("translatedText", "")

        out = asyncio_run(_run())
        return _ok(out) if out else _err("Ceviri alinamadi")
    except Exception as exc:
        return _err(f"Ceviri hatasi: {exc}")


# ------------------------------------------------------------------ sistem
def type_text(text: str) -> dict[str, Any]:
    text = text or ""
    if not text:
        return _err("Bos metin")
    if _win_send_text(text):
        return _ok(f"Yazildi: {text[:60]}")
    pg = _pyautogui()
    if pg:
        pg.typewrite(text)
        return _ok(f"Yazildi: {text[:60]}")
    return _err("Klavye kontrolu icin Windows ya da pyautogui gerekli.")


def press_keys(keys: str) -> dict[str, Any]:
    keys = (keys or "").strip()
    if not keys:
        return _err("Tus yok")
    parts = [p.strip().lower() for p in keys.replace("+", " ").split() if p.strip()]
    if _hotkey_windows(parts):
        return _ok(f"{keys} tuslari gonderildi.")
    pg = _pyautogui()
    if pg:
        try:
            if len(parts) == 1:
                pg.press(parts[0])
            else:
                pg.hotkey(*parts)
            return _ok(f"{keys} tuslari gonderildi.")
        except Exception as exc:
            return _err(f"Tus gonderilemedi: {exc}")
    return _err("Tus gonderimi desteklenmiyor.")


def screenshot() -> dict[str, Any]:
    out = config.CACHE_DIR / f"screen_{int(time.time())}.png"
    try:
        from PIL import ImageGrab  # type: ignore

        img = ImageGrab.grab()
        img.save(out)
        return _ok(f"Ekran goruntusu alindi: {out}", path=str(out))
    except Exception:
        pass
    try:
        import mss  # type: ignore

        with mss.mss() as sct:
            sct.shot(output=str(out))
        return _ok(f"Ekran goruntusu alindi: {out}", path=str(out))
    except Exception:
        pass
    for cmd in (["scrot", str(out)], ["import", "-window", "root", str(out)]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, capture_output=True, timeout=20)
                if out.exists():
                    return _ok(f"Ekran goruntusu alindi: {out}", path=str(out))
            except Exception:
                continue
    return _err("Ekran goruntusu alinamadi (Pillow/mms gerekli).")


def volume(action: str = "up") -> dict[str, Any]:
    action = (action or "up").lower()
    mapping = {"up": "volumeup", "down": "volumedown", "mute": "volumemute", "toggle": "volumemute"}
    key = mapping.get(action, "volumeup")
    if _win_key(VK[key]) or _win_key(VK[key], up=True):
        return _ok(f"Ses {action}.")
    pg = _pyautogui()
    if pg:
        try:
            pg.press(key)
            return _ok(f"Ses {action}.")
        except Exception:
            pass
    if shutil.which("pactl"):
        cmd = {
            "up": ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"],
            "down": ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-10%"],
            "mute": ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"],
        }.get(action, ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"])
        subprocess.run(cmd, capture_output=True)
        return _ok(f"Ses {action}.")
    return _err("Ses kontrolu desteklenmiyor.")


def media(action: str = "play_pause") -> dict[str, Any]:
    action = (action or "play_pause").lower()
    mapping = {
        "play_pause": "playpause", "play": "playpause", "pause": "playpause",
        "next": "next", "prev": "prev", "previous": "prev",
    }
    key = mapping.get(action)
    if key and _win_key(VK[key]):
        return _ok(f"Medya: {action}.")
    pg = _pyautogui()
    if pg and key:
        try:
            pg.press(key)
            return _ok(f"Medya: {action}.")
        except Exception:
            pass
    return _err("Medya kontrolu desteklenmiyor.")


def lock_screen() -> dict[str, Any]:
    if IS_WINDOWS:
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
        return _ok("Ekran kilitlendi.")
    if IS_MAC:
        subprocess.Popen(["pmset", "displaysleepnow"])
        return _ok("Ekran kilitlendi.")
    if shutil.which("loginctl"):
        subprocess.run(["loginctl", "lock-session"], capture_output=True)
        return _ok("Ekran kilitlendi.")
    return _err("Kilitleme desteklenmiyor.")


def sleep_system() -> dict[str, Any]:
    if IS_WINDOWS:
        subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"])
        return _ok("Bilgisayar uyku moduna alindi.")
    if IS_MAC:
        subprocess.Popen(["pmset", "sleepnow"])
        return _ok("Bilgisayar uyku moduna alindi.")
    if shutil.which("systemctl"):
        subprocess.run(["systemctl", "suspend"], capture_output=True)
        return _ok("Bilgisayar uyku moduna alindi.")
    return _err("Uyutma desteklenmiyor.")


def power(action: str = "shutdown") -> dict[str, Any]:
    action = (action or "shutdown").lower()
    if IS_WINDOWS:
        flag = "/s" if action == "shutdown" else "/r"
        subprocess.Popen(["shutdown", flag, "/t", "60"])
        return _ok("60 saniye sonra " + ("kapatilacak" if action == "shutdown" else "yeniden baslatilacak") + " (iptal: shutdown /a)")
    if IS_MAC:
        subprocess.Popen(["osascript", "-e", 'tell app "System Events" to shut down'])
        return _ok("Sistem kapatiliyor.")
    if shutil.which("systemctl"):
        subprocess.run(["systemctl", "poweroff" if action == "shutdown" else "reboot"], capture_output=True)
        return _ok("Sistem " + ("kapatiliyor" if action == "shutdown" else "yeniden baslatiyor") + ".")
    return _err("Guc komutu desteklenmiyor.")


def system_info() -> dict[str, Any]:
    lines = [f"OS: {platform.system()} {platform.release()}", f"Makine: {platform.machine()}"]
    try:
        import psutil  # type: ignore

        lines.append(f"CPU: {psutil.cpu_percent(interval=0.2)}% ({psutil.cpu_count()} cekirdek)")
        mem = psutil.virtual_memory()
        lines.append(f"RAM: {mem.used // (1024**2)} MB / {mem.total // (1024**2)} MB (%{mem.percent})")
        try:
            bat = psutil.sensors_battery()
            if bat:
                lines.append(f"Batarya: %{bat.percent}")
        except Exception:
            pass
        disk = psutil.disk_usage("/")
        lines.append(f"Disk: {disk.used // (1024**3)} GB / {disk.total // (1024**3)} GB")
    except Exception:
        pass
    return _ok("\n".join(lines), telemetry=lines)


def list_dir(path: str = ".") -> dict[str, Any]:
    p = Path(path).expanduser()
    if not p.exists():
        return _err(f"Klasor yok: {p}")
    try:
        items = []
        for entry in sorted(p.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))[:200]:
            kind = "📁" if entry.is_dir() else "📄"
            size = ""
            if entry.is_file():
                size = f"  {entry.stat().st_size // 1024} KB"
            items.append(f"{kind} {entry.name}{size}")
        return _ok("\n".join(items) or "(bos)")
    except Exception as exc:
        return _err(f"Listelenemedi: {exc}")


def search_files(pattern: str, root: str = ".", limit: int = 50) -> dict[str, Any]:
    pattern = (pattern or "").strip()
    root_path = Path(root).expanduser()
    if not pattern:
        return _err("Arama deseni bos")
    if not root_path.exists():
        return _err(f"Klasor yok: {root_path}")
    hits = []
    try:
        for entry in root_path.rglob(f"*{pattern}*"):
            if len(hits) >= limit:
                break
            hits.append(str(entry))
    except Exception as exc:
        return _err(f"Arama hatasi: {exc}")
    return _ok("\n".join(hits) or f"'{pattern}' bulunamadi.")


def read_file(path: str) -> dict[str, Any]:
    p = Path(path).expanduser()
    if not p.exists():
        return _err(f"Dosya yok: {p}")
    try:
        text = p.read_text("utf-8", errors="replace")
        return _ok(text[:6000] or "(bos dosya)", path=str(p))
    except Exception as exc:
        return _err(f"Okunamadi: {exc}")


def write_file(path: str, content: str) -> dict[str, Any]:
    p = Path(path).expanduser()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content or "", "utf-8")
        return _ok(f"Yazildi: {p}", path=str(p))
    except Exception as exc:
        return _err(f"Yazilamadi: {exc}")


def create_dir(path: str) -> dict[str, Any]:
    p = Path(path).expanduser()
    try:
        p.mkdir(parents=True, exist_ok=True)
        return _ok(f"Klasor olusturuldu: {p}")
    except Exception as exc:
        return _err(f"Olusturulamadi: {exc}")


def delete_file(path: str) -> dict[str, Any]:
    p = Path(path).expanduser()
    if not p.exists():
        return _err(f"Dosya yok: {p}")
    try:
        if p.is_dir():
            import shutil as _sh

            _sh.rmtree(p)
        else:
            p.unlink()
        return _ok(f"Silindi: {p}")
    except Exception as exc:
        return _err(f"Silinemedi: {exc}")


def clipboard(action: str = "get", text: str = "") -> dict[str, Any]:
    action = (action or "get").lower()
    try:
        import pyperclip  # type: ignore

        if action == "set":
            pyperclip.copy(text)
            return _ok("Panoya kopyalandi.")
        value = pyperclip.paste()
        return _ok(value or "(pano bos)")
    except Exception:
        if action == "set":
            if IS_WINDOWS:
                subprocess.Popen(["clip"], input=(text or "").encode("utf-16-le"), shell=False)
                return _ok("Panoya kopyalandi.")
            return _err("Pano araci yok (pyperclip gerekli).")
        return _err("Pano okunamadi (pyperclip gerekli).")


def set_timer(seconds: int, label: str = "") -> dict[str, Any]:
    seconds = int(seconds)

    def _fire():
        time.sleep(max(0, seconds))
        try:
            from . import voice

            voice.Speaker().speak_sync(f"Patron, {label or 'zamanlayici'} suresi doldu.")
        except Exception:
            pass
        try:
            if IS_WINDOWS:
                subprocess.Popen(
                    ["powershell", "-NoProfile", "-Command",
                     "[console]::beep(800,500);[console]::beep(1000,500)"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
        except Exception:
            pass

    threading.Thread(target=_fire, daemon=True).start()
    return _ok(f"{seconds} saniye sonra hatirlatma kuruldu ({label or 'sessiz'}).")


def notes(action: str = "remember", text: str = "", query: str = "") -> dict[str, Any]:
    action = (action or "remember").lower()
    if action == "remember":
        memory.remember(text)
        return _ok(f"Not kaydedildi: {text}")
    if action == "recall":
        hits = memory.recall(query or text)
        if not hits:
            return _ok("Eslesen not yok.")
        return _ok("\n".join(f"- {h['text']}" for h in hits))
    return _err("Bilinmeyen not islemi.")


def run_shell(command: str) -> dict[str, Any]:
    command = (command or "").strip()
    if not command:
        return _err("Bos komut")
    try:
        proc = subprocess.run(
            command, shell=True, capture_output=True, timeout=120, text=True, errors="replace"
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        return _ok(out.strip()[:4000] or f"Kod {proc.returncode}", code=proc.returncode)
    except Exception as exc:
        return _err(f"Komut hatasi: {exc}")
