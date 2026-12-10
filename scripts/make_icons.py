"""Uygulama ikonlarini uretir (Pillow). Zaten uretilmis ikonlar depoda var."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "icons"
OUT.mkdir(parents=True, exist_ok=True)

BG = (3, 10, 18)
CYAN = (53, 230, 255)
AMBER = (255, 179, 0)


def _radial(size: int, inner, outer, power: float = 1.0) -> Image.Image:
    img = Image.new("RGB", (size, size), outer)
    px = img.load()
    cx = cy = size / 2
    maxd = (size / 2) ** 2
    for y in range(size):
        for x in range(size):
            d = ((x - cx) ** 2 + (y - cy) ** 2) / maxd
            t = min(1.0, d ** power)
            px[x, y] = tuple(int(inner[i] + (outer[i] - inner[i]) * t) for i in range(3))
    return img


def _logo(size: int, with_bg: bool = True, fg_ratio: float = 0.78) -> Image.Image:
    img = _radial(size, (8, 30, 48), BG, 1.6) if with_bg else Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    c = size / 2
    r = size * fg_ratio / 2

    for i, (frac, width, color) in enumerate(
        [(0.94, 0.012, CYAN), (0.78, 0.022, (90, 240, 255)), (0.62, 0.014, (14, 125, 153))]
    ):
        rr = r * frac
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=color + (230,), width=max(1, int(size * width)))

    d.arc(
        [c - r * 0.88, c - r * 0.88, c + r * 0.88, c + r * 0.88],
        start=-40, end=140, fill=CYAN + (255,), width=max(2, int(size * 0.028)),
    )
    d.arc(
        [c - r * 0.88, c - r * 0.88, c + r * 0.88, c + r * 0.88],
        start=150, end=300, fill=AMBER + (255,), width=max(2, int(size * 0.022)),
    )

    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow, "RGBA")
    gr = r * 0.34
    gd.ellipse([c - gr, c - gr, c + gr, c + gr], fill=(140, 245, 255, 230))
    glow = glow.filter(ImageFilter.GaussianBlur(size * 0.06))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    d = ImageDraw.Draw(img, "RGBA")
    gr = r * 0.26
    d.ellipse([c - gr, c - gr, c + gr, c + gr], fill=(235, 253, 255, 255))
    return img


def main() -> None:
    for size in (48, 72, 96, 144, 192, 256, 512):
        img = _logo(size)
        img.convert("RGB").save(OUT / f"icon-{size}.png")
    for size in (48, 72, 96, 144, 192, 432):
        _logo(size, with_bg=False, fg_ratio=0.52).save(OUT / f"foreground-{size}.png")
    _radial(432, (10, 34, 52), BG, 1.4).save(OUT / "background-432.png")
    img = _logo(256)
    img.save(OUT / "icon-256.png")
    img.save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    print("Ikonlar uretildi:", OUT)


if __name__ == "__main__":
    main()
