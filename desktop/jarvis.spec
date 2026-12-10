# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller tanimi: tek dosya Jarvis.exe uretir."""
import os

from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
UI = os.path.join(ROOT, "ui")
ICON = os.path.join(ROOT, "assets", "icons", "icon-256.png")

datas = [(UI, "ui")]
if os.path.exists(ICON):
    datas.append((ICON, "assets/icons"))

binaries = []
hiddenimports = (
    collect_submodules("jarvis")
    + [
        "uvicorn.logging",
        "uvicorn.loops.auto",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan.on",
        "numpy",
        "httpx",
    ]
)

# pywebview: pencere motoru. Windows'ta EdgeWebView2/WinForms kullanir.
try:
    from PyInstaller.utils.hooks import collect_all

    d, b, h = collect_all("webview")
    datas += d
    binaries += b
    hiddenimports += h
except Exception:
    hiddenimports += ["webview", "webview.platforms.edgechromium", "webview.platforms.winforms"]

# push-to-talk ve mikrofon
for extra in ("keyboard", "keyboard._winkeyboard", "sounddevice"):
    try:
        hiddenimports += collect_submodules(extra)
    except Exception:
        hiddenimports.append(extra)

a = Analysis(
    [os.path.join(ROOT, "desktop", "main.py")],
    pathex=[ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "pandas", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Jarvis",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON if os.path.exists(ICON) else None,
)
