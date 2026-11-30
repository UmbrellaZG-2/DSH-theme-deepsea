"""Produce the final skin assets: transparent WebP cutouts + the opaque backdrop,
then bake everything into a single ``hero-full.webp``.

Run:  python tools/build_assets.py
Writes assets/<key>.webp, assets/hero-full.webp and assets/manifest.json.

Why a baked composite?  As five separate ``body::before`` background layers the
artwork positions drift with the window aspect ratio, and the shipped CSS has to
restate sizes/positions for narrow viewports.  Baking the backdrop + the five
cutouts into one image (at the design composition) means the dev preview and the
live browser render the *same pixels*, and the runtime only needs one
``background: #04080f url(hero-full.webp) center / cover fixed`` declaration.
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageEnhance

from cutout import cutout

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "image"
OUT = ROOT / "assets"

# key -> (file, checker cell px, palette tolerance, target max height, quality, trim)
JOBS = {
    "hero": ("hero.png", 8.6, 20, 900, 88, 0.0),
    "ribbon": ("ribbon.png", 16.7, 26, 760, 86, 0.0),
    "pendant": ("pendant.png", 12.7, 24, 640, 88, 0.0),
    "hourglass": ("hourglass.png", 11.8, 34, 560, 88, 0.004),
    "cat": ("cat.png", 23.7, 24, 400, 86, 0.0),
    "lantern": ("lantern.png", 16.9, 22, 520, 88, 0.0),
}
OPAQUE = {"backdrop": ("backdrop.png", 1600)}

# --- baked hero composite -------------------------------------------------
# ~4:3 canvas (1.3:1). This image is painted on the CONTENT COLUMN only (right
# of the ~280px sidebar), so `cover` crops by the content aspect, not the window.
# Content aspect runs ~1.14 (1100w) .. ~1.58 (1920w); at those extremes `cover`
# crops <=6.2% horizontally / <=8.9% vertically, so a >=10% safe area keeps every
# piece fully visible.
HERO_REF = (1560, 1200)
HERO_QUALITY = 80

# key -> (height fraction of the canvas, anchor-x, inset-x fraction,
#         anchor-y, inset-y fraction).  The single source of truth for the
#         composition — preview_layout.py just scales the baked image.
LAYOUT = [
    ("hero", 0.407, "right", 0.10, "bottom", 0.11),   # whale-song maiden, bottom-right
    ("ribbon", 0.244, "left", 0.10, "top", 0.11),      # kelp ribbon, top-left
    ("pendant", 0.203, "right", 0.10, "top", 0.11),    # abyss-pearl pendant, top-right
    ("hourglass", 0.220, "left", 0.10, "top", 0.40),   # sunken hourglass, mid-left
    ("cat", 0.179, "left", 0.10, "bottom", 0.11),      # baby whale in shell, bottom-left
]


def lift(im: Image.Image, gain: float = 1.16, sat: float = 1.10) -> Image.Image:
    """The artwork sits on a near-black water column; a touch of gain keeps it legible."""
    return ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(gain)).enhance(sat)


def fit_height(im: Image.Image, maxh: int) -> Image.Image:
    if im.height <= maxh:
        return im
    w = round(im.width * maxh / im.height)
    return im.resize((w, maxh), Image.LANCZOS)


def cover(im: Image.Image, w: int, h: int) -> Image.Image:
    """Scale to fill w*h (CSS `cover`) and centre-crop the overflow."""
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (im.width - w) // 2
    top = (im.height - h) // 2
    return im.crop((left, top, left + w, top + h))


def compose_hero(base: Image.Image, arts: dict[str, Image.Image]) -> Image.Image:
    w, h = HERO_REF
    canvas = cover(base.convert("RGB"), w, h).convert("RGBA")
    for key, hf, ax, ix, ay, iy in LAYOUT:
        art = arts[key]
        nh = max(1, round(hf * h))
        nw = max(1, round(nh * art.width / art.height))
        art = art.resize((nw, nh), Image.LANCZOS)
        x = round(ix * w) if ax == "left" else w - round(ix * w) - nw
        y = round(iy * h) if ay == "top" else h - round(iy * h) - nh
        canvas.alpha_composite(art, (x, y))
    return canvas.convert("RGB")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    manifest: dict = {}
    base: Image.Image | None = None
    for key, (name, maxw) in OPAQUE.items():
        im = Image.open(SRC / name).convert("RGB")
        # The painting is more violet than the skin's cyan accents; pull it toward
        # deep water so the two do not fight, and keep it dark enough for text.
        im = ImageEnhance.Color(im).enhance(0.82)
        im = ImageEnhance.Brightness(im).enhance(0.94)
        if im.width > maxw:
            im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
        path = OUT / f"{key}.webp"
        im.save(path, "WEBP", quality=84, method=6)
        manifest[key] = {"file": path.name, "w": im.width, "h": im.height,
                         "bytes": path.stat().st_size, "opaque": True}
        print(f"[opaque] {key:10s} {im.width}x{im.height} {path.stat().st_size/1024:6.0f} KiB")
        if key == "backdrop":
            base = im

    arts: dict[str, Image.Image] = {}
    for key, (name, cell, tol, maxh, q, trim) in JOBS.items():
        im, info = cutout(str(SRC / name), cell, tol=tol, share=0.10, trim=trim)
        im = fit_height(lift(im), maxh)
        path = OUT / f"{key}.webp"
        im.save(path, "WEBP", quality=q, method=6, exact=True)
        manifest[key] = {"file": path.name, "w": im.width, "h": im.height,
                         "bytes": path.stat().st_size, "cut": round(info["cut"], 3)}
        print(f"[cutout] {key:10s} {im.width}x{im.height} {path.stat().st_size/1024:6.0f} KiB"
              f" cut={info['cut']*100:.1f}%")
        arts[key] = im

    if base is None:
        raise SystemExit("backdrop.png missing")
    hero = compose_hero(base, arts)
    hp = OUT / "hero-full.webp"
    hero.save(hp, "WEBP", quality=HERO_QUALITY, method=6)
    manifest["hero_full"] = {"file": hp.name, "w": hero.width, "h": hero.height,
                             "bytes": hp.stat().st_size, "opaque": True, "composite": True}
    print(f"[hero-full] {hero.width}x{hero.height} {hp.stat().st_size/1024:6.0f} KiB")

    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total = sum(v["bytes"] for v in manifest.values())
    print(f"[manifest] {len(manifest)} entries, total {total/1024:.0f} KiB -> assets/manifest.json")


if __name__ == "__main__":
    main()
