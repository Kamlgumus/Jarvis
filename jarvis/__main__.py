"""python -m jarvis  ->  masaustu uygulamasi."""
from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jarvis", description="Jarvis AI asistani")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("app", help="Masaustu uygulamasini baslat")
    sub.add_parser("serve", help="Sadece API sunucusunu baslat")
    sub.add_parser("cli", help="Komut satirindan sohbet")
    ptt = sub.add_parser("talk", help="Tek seferlik sesli komut")
    ptt.add_argument("--text", default="", help="Yazili komut (bos ise mikrofon)")
    for sp in sub.choices.values():
        # SUPPRESS: alt komut verilmezse ust parser'daki deger korunur
        sp.add_argument("--host", default=argparse.SUPPRESS)
        sp.add_argument("--port", type=int, default=argparse.SUPPRESS)
    for p in (parser,):
        p.add_argument("--host", default=None)
        p.add_argument("--port", type=int, default=None)
    args = parser.parse_args(argv)

    from . import config

    cfg = config.load()
    host = args.host or (cfg.get("server", {}) or {}).get("host", "127.0.0.1")
    port = args.port or int((cfg.get("server", {}) or {}).get("port", 8765))

    if args.cmd == "serve":
        from .server import run

        run(host=host, port=port)
        return 0
    if args.cmd == "app":
        from .desktop import main as desktop_main

        desktop_main()
        return 0
    if args.cmd == "talk":
        import asyncio

        from .agent import Agent

        text = args.text
        if not text:
            from . import voice

            path = config.CACHE_DIR / "talk.wav"
            print("Konusuyun...")
            voice.record_wav(path, seconds=10.0)
            try:
                text = voice.transcribe(path)
            except Exception as exc:
                print(f"STT hatasi: {exc}")
                return 1
        result = asyncio.run(Agent(cfg).run(text))
        print(result["reply"])
        try:
            from . import voice as v

            speech = asyncio.run(v.Speaker().synthesize(result["reply"]))
            if speech.get("ok"):
                from .desktop import play_audio

                play_audio(speech["path"])
        except Exception:
            pass
        return 0
    if args.cmd == "cli":
        import asyncio

        from .agent import Agent

        text = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else input("Jarvis> ")
        result = asyncio.run(Agent(cfg).run(text))
        print(result["reply"])
        return 0

    from .desktop import main as desktop_main

    desktop_main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
