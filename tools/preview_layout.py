"""Render the *shipping* skin, faithfully, at a given viewport size.

    python tools/preview_layout.py                     # default sizes
    python tools/preview_layout.py 1282 821            # one size
    python tools/preview_layout.py 1282 821 out/x.png  # one size, explicit path

Unlike the old version this does NOT invent a composition: it loads the baked
``assets/hero-full.webp`` (the exact pixels the browser paints) and applies only
the two overlays the runtime CSS really has — a gentle vertical deep-water scrim
and the top light column + bottom mint glow.  No pocket ellipse, no repeating
stripe, no debug column lines.  So "preview looks right" == "real looks right",
by construction.

Writes ``assets/_debug/preview_<W>x<H>.png``.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT = ASSETS / "_debug"

# --- MUST MATCH theme/skin.css (build_bundle.py) --------------------------
# html linear-gradient(top->bottom) over the baked art.
HTML_STOPS = [(0.00, (3, 10, 20), 0.14), (0.30, (3, 10, 20), 0.04),
              (0.62, (3, 10, 20), 0.05), (1.00, (3, 10, 20), 0.18)]
# body::after light column: radial 130% 60% at 50% -14%, rgba(95,227,255,.16)
LIGHT_COL = ((0.50, -0.14), (1.30, 0.60), (95, 227, 255), 0.16, 1.0)
# body::after bottom mint glow: radial 120% 46% at 50% 86%, rgba(95,227,255,.10)
MINT_GLOW = ((0.50, 0.86), (1.20, 0.46), (127, 255, 212), 0.10, 0.70)
# Window layout of the real client: a 280px sidebar column on the left and a ~38px
# custom titlebar strip on top. The art is painted ONLY inside the content column
# (x >= SIDEBAR_PX, y >= TITLEBAR_PX); everything else is the plain panel colour.
SIDEBAR_PX = 280
TITLEBAR_PX = 38
PANEL_RGB = (6, 15, 25)   # --dsw-specific-sidebar-fill  (#060f19)
# -------------------------------------------------------------------------


def cover(im: Image.Image, w: int, h: int) -> Image.Image:
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (im.width - w) // 2
    top = (im.height - h) // 2
    return im.crop((left, top, left + w, top + h))


def _over(art: np.ndarray, color, alpha: np.ndarray) -> np.ndarray:
    """Composite a solid colour over RGB float image with per-pixel alpha."""
    a = alpha[..., None]
    c = np.array(color, dtype=np.float32)
    return art * (1.0 - a) + c * a


def _radial_alpha(w, h, center, radius, a0, stop):
    cx, cy = center[0] * w, center[1] * h
    rx, ry = radius[0] * w, radius[1] * h
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    # opaque at centre, fades to 0 at t == stop (matches a gradient's `transparent`)
    a = a0 * np.clip(1.0 - t / stop, 0.0, 1.0)
    return a


def render(w: int, h: int, dest: Path) -> Path:
    # 0) whole window is the plain panel colour; the water fills only the content
    #    column to the right of the sidebar and below the titlebar strip.
    canvas = np.empty((h, w, 3), dtype=np.float32)
    canvas[:, :] = np.array(PANEL_RGB, dtype=np.float32)

    x0 = min(SIDEBAR_PX, w)
    y0 = min(TITLEBAR_PX, h)
    cw, ch = max(1, w - x0), max(1, h - y0)

    art = np.asarray(cover(Image.open(ASSETS / "hero-full.webp").convert("RGB"), cw, ch),
                     dtype=np.float32)

    # 1) vertical deep-water scrim (over the content column only)
    ys = np.linspace(0.0, 1.0, ch, dtype=np.float32)
    for (t0, c0, a0), (t1, c1, a1) in zip(HTML_STOPS, HTML_STOPS[1:]):
        m = (ys >= t0) & (ys <= t1)
        if not m.any():
            continue
        f = ((ys[m] - t0) / max(t1 - t0, 1e-6))[..., None, None]
        col = (np.array(c0) * (1 - f) + np.array(c1) * f)  # (n,1,3)
        al = (a0 * (1 - f[..., 0]) + a1 * f[..., 0])       # (n,1)
        art[m] = art[m] * (1 - al[..., None]) + col * al[..., None]

    # 2) canopy light column + bottom mint glow (relative to the content column)
    art = _over(art, LIGHT_COL[2], _radial_alpha(cw, ch, LIGHT_COL[0], LIGHT_COL[1],
                                                  LIGHT_COL[3], LIGHT_COL[4]))
    art = _over(art, MINT_GLOW[2], _radial_alpha(cw, ch, MINT_GLOW[0], MINT_GLOW[1],
                                                  MINT_GLOW[3], MINT_GLOW[4]))

    canvas[y0:h, x0:w, :] = art
    # hairline divider between sidebar panel and artwork
    if x0 > 0:
        canvas[y0:h, x0 - 1, :] = (canvas[y0:h, x0 - 1, :] * 0.90
                                   + np.array((120, 214, 255), dtype=np.float32) * 0.10)

    dest.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), "RGB").save(dest)
    return dest


def main() -> None:
    args = sys.argv[1:]
    if args:
        w, h = int(args[0]), int(args[1])
        dest = Path(args[2]) if len(args) > 2 else OUT / f"preview_{w}x{h}.png"
        p = render(w, h, dest)
        print(f"wrote {p.relative_to(ROOT)}  ({w}x{h})")
        return
    for w, h in [(1282, 821), (1100, 760), (1440, 900), (1920, 1080)]:
        p = render(w, h, OUT / f"preview_{w}x{h}.png")
        print(f"wrote {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
