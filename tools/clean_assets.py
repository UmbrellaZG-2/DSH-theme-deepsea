"""Extract transparent theme assets from the raw images in ./image.

Every raw file has a fake "transparency" checkerboard baked in and was re-saved as
JPEG/WebP, so those squares are real pixels. Colour-keying them is hopeless (the dark
square matches the artwork's own near-black, and the seams are a third grey). But the
checkerboard is a PERIODIC GRID, and the artwork is flat vector art, so the two live in
different frequency bands:

  1. remove the grid with a comb notch filter: zero every spatial frequency that is a
     multiple of 1/(2*cell) in u or in v. The checker vanishes, the artwork (whose energy
     sits near DC) is untouched -> the background becomes one flat colour,
  2. the flat colour is the mean of the two checker squares; pixels within `tol` of it are
     background. Enclosed checker patches (between hair strands, inside bubbles) go too,
     which is what we want,
  3. `--keep-border` mode: instead of a colour key, only the flat-background region that
     is CONNECTED to the image border is cut, for artwork whose own colours sit too close
     to the checker (the lantern's dark frame). Enclosed patches then stay opaque,
  4. silhouettes get a soft rim, the transparent margin is cropped, and assets/<key>.webp
     plus assets/manifest.json are written.

usage:  python tools/clean_assets.py [--debug] [--only KEY]
needs Pillow + numpy.
"""
from __future__ import annotations

import io
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "image"
OUT = ROOT / "assets"

# key -> (source file, checker cell size in px, mode)
# mode: "opaque" | "all" (key every patch of flat background) | "border" (only the patch
# connected to the border, for artwork that is itself very dark)
JOBS = [
    ("backdrop",  "backdrop.png",  None, "opaque"),
    ("hero",      "hero.png",      23, "all"),
    ("ribbon",    "ribbon.png",    16, "all"),
    ("pendant",   "pendant.png",   20, "all"),
    ("hourglass", "hourglass.png", 18, "all"),
    ("cat",       "cat.png",       24, "all"),
    ("lantern",   "lantern.png",   16, "border"),
]

TOL = 10               # per-pixel distance to the flattened background colour
RING = 1.6 / 1024.0    # notch width, in cycles/pixel (normalised by long side later)
FEATHER_SOFT = 0.55    # opacity kept for the anti-aliased rim


def _shift(m: np.ndarray, dy: int, dx: int) -> np.ndarray:
    return np.roll(np.roll(m, dy, axis=0), dx, axis=1)


def neighbours(m: np.ndarray) -> np.ndarray:
    n = np.zeros(m.shape, dtype=np.int16)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                n += _shift(m, dy, dx)
    return n


def neighbour_mean(a: np.ndarray, solid: np.ndarray, r: int = 2) -> np.ndarray:
    acc = np.zeros(a.shape, dtype=np.float64)
    wsum = np.zeros(solid.shape, dtype=np.float64)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            w = 1.0 / (1.0 + abs(dy) + abs(dx))
            sh = _shift(solid, dy, dx).astype(np.float64) * w
            acc += _shift(a, dy, dx) * sh[..., None]
            wsum += sh
    return acc / np.maximum(wsum, 1e-6)[..., None]


def notch_grid(img: np.ndarray, cell: int, keep_below: float = 0.62) -> np.ndarray:
    """Comb-notch the checker frequency, keeping all frequencies below the first notch."""
    h, w = img.shape[:2]
    fu = np.fft.rfftfreq(w)                      # cycles / px, half spectrum (rfft2 last axis)
    fv = np.fft.fftfreq(h)                       # full spectrum (first axis)
    f0 = 1.0 / (2.0 * cell)                      # first checker harmonic
    # a frequency passes when it is far from every multiple of f0
    du = np.abs(fu / f0 - np.round(fu / f0)) * f0
    dv = np.abs(fv / f0 - np.round(fv / f0)) * f0
    tol = 1.2 / max(h, w)
    # keep the low-frequency band around DC regardless (that is the artwork)
    low_u = np.abs(fu) < f0 * keep_below
    low_v = np.abs(fv) < f0 * keep_below
    pass_u = (du > tol) | low_u
    pass_v = (dv > tol) | low_v
    mask = pass_v[:, None] & pass_u[None, :]
    out = np.empty_like(img)
    for c in range(img.shape[2]):
        spec = np.fft.rfft2(img[..., c])
        out[..., c] = np.fft.irfft2(spec * mask, s=(h, w))
    return out


def border_flood(mask: np.ndarray) -> np.ndarray:
    h, w = mask.shape
    seen = np.zeros((h, w), dtype=bool)
    q: deque = deque()
    for x in range(w):
        for y in (0, h - 1):
            if mask[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if mask[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def cut(raw: Image.Image, cell: int, mode: str) -> tuple[Image.Image, np.ndarray, np.ndarray]:
    a = np.asarray(raw.convert("RGB")).astype(np.float64)
    h, w = a.shape[:2]
    flat = notch_grid(a, cell)
    # the flattened background is the median of the border band (artwork does not touch it)
    band = np.concatenate([flat[:6].reshape(-1, 3), flat[-6:].reshape(-1, 3),
                           flat[:, :6].reshape(-1, 3), flat[:, -6:].reshape(-1, 3)])
    bg_col = np.median(band, axis=0)
    near = np.abs(flat - bg_col).max(axis=-1)
    raw_near = np.abs(a - bg_col).max(axis=-1)
    mask = (near <= TOL) & (raw_near <= TOL * 2.6)
    if mode == "border":
        mask = border_flood(mask)

    solid = ~mask
    speck = solid & (near <= TOL)
    out = a.copy()
    if speck.any():
        retint = neighbour_mean(a, solid & ~speck, 2)
        out[speck] = retint[speck]
    rim = solid & (neighbours(mask) >= 1)
    alpha = np.full((h, w), 255.0)
    alpha[rim] = FEATHER_SOFT * 255.0
    blur = np.asarray(Image.fromarray(alpha.astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.9)), dtype=np.float64)
    alpha[rim] = np.minimum(alpha[rim], blur[rim])
    alpha = np.where(solid, np.clip(alpha, 0, 255), 0)
    rgba = np.dstack([np.clip(out, 0, 255).astype(np.uint8), alpha.astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA"), mask, bg_col


def main() -> int:
    OUT.mkdir(exist_ok=True)
    debug = OUT / "_debug"
    want_debug = "--debug" in sys.argv
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    if want_debug:
        debug.mkdir(exist_ok=True)
    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    for key, src_name, cell, mode in JOBS:
        if only and key != only:
            continue
        if not (SRC / src_name).is_file():
            print(f"[skip] missing image/{src_name}")
            continue
        raw = Image.open(SRC / src_name)
        mask = None
        if mode == "opaque":
            im = raw.convert("RGBA")
        else:
            im, mask, bg_col = cut(raw, cell, mode)
            box = im.getbbox()
            if box:
                l, t, r, b = box
                im = im.crop((max(0, l - 6), max(0, t - 6),
                              min(im.width, r + 6), min(im.height, b + 6)))
        if want_debug and mask is not None:
            vis = np.dstack([np.asarray(raw.convert("RGB")), np.full(mask.shape, 255)])
            vis[mask] = [255, 0, 128, 255]
            Image.fromarray(vis.astype(np.uint8)).save(debug / f"{key}_bg.png")
        buf = io.BytesIO()
        if mode == "opaque":
            im.convert("RGB").save(buf, format="WEBP", quality=92, method=5)
        else:
            im.save(buf, format="WEBP", lossless=(key == "hero"), quality=93, method=5)
        (OUT / f"{key}.webp").write_bytes(buf.getvalue())
        manifest[key] = {"file": f"{key}.webp", "w": im.width, "h": im.height}
        cut_pct = 100.0 if mask is None else 100.0 * mask.mean()
        print(f"[ok] {key:10s} {im.width:5d}x{im.height:<5d} cut={cut_pct:5.1f}% "
              f"bg={tuple(int(v) for v in bg_col) if mask is not None else '-'}")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[manifest] {len(manifest)} entries -> assets/manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())