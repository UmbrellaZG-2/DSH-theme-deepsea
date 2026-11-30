"""Cut the baked-in transparency checkerboard out of the generated art.

The art has no alpha; each image carries a painted checkerboard that was resampled and
re-saved as JPEG/WebP, so its grid drifts and its seams are blurred. Global colour keys,
cell medians and frequency notches all fail on that.

What actually separates background from artwork is BIMODALITY: a real checkerboard region
contains, inside any window a few cells wide, both background colours. A flat white apron,
a dark lantern frame or a smooth blue dress contains only one. So:

  * the two background colours come from the outer frame of the image (always background);
  * a pixel is background when it matches one of those two colours AND the window around it
    contains a healthy share of BOTH colours.

That is phase-independent, drift-proof, and it protects artwork that shares a colour with
one of the squares.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter


def _box(a: np.ndarray, r: int) -> np.ndarray:
    """Mean over a (2r+1)^2 window, via an integral image."""
    ii = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    h, w = a.shape
    y0 = np.clip(np.arange(h) - r, 0, h)
    y1 = np.clip(np.arange(h) + r + 1, 0, h)
    x0 = np.clip(np.arange(w) - r, 0, w)
    x1 = np.clip(np.arange(w) + r + 1, 0, w)
    s = ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)] - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)]
    n = (y1 - y0)[:, None] * (x1 - x0)[None, :]
    return s / np.maximum(n, 1)


def frame_palette(img: np.ndarray, b: int = 26) -> np.ndarray:
    """The two checkerboard colours, k-means'd out of the four image corners."""
    h, w = img.shape[:2]
    px = np.concatenate([
        img[:b, :b].reshape(-1, 3), img[:b, -b:].reshape(-1, 3),
        img[-b:, :b].reshape(-1, 3), img[-b:, -b:].reshape(-1, 3)])
    lum = px.mean(axis=1, keepdims=True)
    c0 = px[lum.argmin()].copy()
    c1 = px[lum.argmax()].copy()
    for _ in range(12):
        d0 = np.abs(px - c0).max(axis=1)
        d1 = np.abs(px - c1).max(axis=1)
        m = d0 <= d1
        if m.sum() < 8 or (~m).sum() < 8:
            break
        c0 = np.median(px[m], axis=0)
        c1 = np.median(px[~m], axis=0)
    return np.array([c0, c1], dtype=np.float64)


def alpha_from_checker(img: np.ndarray, cell: float, tol: float = 20.0,
                       share: float = 0.10, pal: np.ndarray | None = None) -> np.ndarray:
    """Boolean background mask."""
    pal = frame_palette(img) if pal is None else pal
    d = np.minimum(np.abs(img - pal[0]).max(axis=-1), np.abs(img - pal[1]).max(axis=-1))
    near = d <= tol
    r = max(2, int(round(cell * 1.1)))
    lo = _box((d <= tol + 6).astype(np.float32) * (d >= 0) * (np.abs(img - pal[0]).max(axis=-1) <= tol + 6).astype(np.float32), r)
    hi = _box((np.abs(img - pal[1]).max(axis=-1) <= tol + 6).astype(np.float32), r)
    bimodal = (lo >= share) & (hi >= share)
    return near & bimodal


def clean(mask: np.ndarray, min_area: int = 40) -> np.ndarray:
    """Drop tiny background specks and tiny artwork specks (open/close by area)."""
    img = Image.fromarray((mask * 255).astype(np.uint8))
    img = img.filter(ImageFilter.MedianFilter(3))
    a = np.asarray(img) > 127
    return a


def labelled(mask: np.ndarray, min_area: int = 1) -> tuple[np.ndarray, list]:
    """4-connected components of `mask`; returns (label image, [(area, ys, xs)])."""
    from collections import deque
    h, w = mask.shape
    lab = np.zeros((h, w), dtype=np.int32)
    comps = []
    n = 0
    for y0 in range(h):
        row = mask[y0]
        for x0 in range(w):
            if not row[x0] or lab[y0, x0]:
                continue
            n += 1
            q = deque([(y0, x0)])
            lab[y0, x0] = n
            pts = []
            while q:
                y, x = q.popleft()
                pts.append((y, x))
                for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n
                        q.append((ny, nx))
            if len(pts) >= min_area:
                yy, xx = zip(*pts)
                comps.append((len(pts), np.array(yy), np.array(xx)))
            else:
                lab[np.array([p[0] for p in pts]), np.array([p[1] for p in pts])] = 0
    return lab, comps


def trim_islands(im: Image.Image, frac: float = 0.004, min_px: int = 60) -> tuple[Image.Image, int]:
    """Drop opaque islands below `max(min_px, total*frac)` pixels.

    A loose palette tolerance leaves stray crumb-sized opaque islands just outside the
    silhouette (JPEG-smeared checker), and a halo around the whole piece when the tolerance
    is low. Keeping only the large islands removes that rim without touching the artwork,
    whose parts are all one connected body or comfortably above the threshold.
    """
    arr = np.asarray(im.convert("RGBA"))
    solid = arr[..., 3] > 128
    lab, _ = labelled(solid, min_area=min_px)
    ids, counts = np.unique(lab, return_counts=True)
    thr = max(min_px, solid.sum() * frac)
    keep = [int(i) for i, c in zip(ids, counts) if i != 0 and c >= thr]
    out = arr.copy()
    out[..., 3] = np.where(np.isin(lab, keep), arr[..., 3], 0)
    return Image.fromarray(out, "RGBA"), len(keep)


def cutout(path: str, cell: float, tol: float = 20.0, share: float = 0.10,
           feather: float = 0.8, shrink: int = 1,
           despeckle: int = 0, trim: float = 0.0) -> tuple[Image.Image, dict]:
    """Cut the checkerboard out.

    `despeckle` runs a median of that kernel over the RGB channels before cropping. Glass
    and glow regions keep a faint checker that matches neither palette colour (the art is
    translucent there), so it cannot be keyed away; a median one cell wide erases that
    periodic texture while preserving the flat-vector edges, because the artwork is flat
    and the texture is not.
    """
    img = Image.open(path).convert("RGB")
    a = np.asarray(img).astype(np.float64)
    pal = frame_palette(a)
    mask = alpha_from_checker(a, cell, tol, share, pal)
    mask = clean(mask)
    # keep the big background field (typical cell-sized leftovers are dropped later)
    lab, comps = labelled(mask, min_area=8)
    solid = ~mask
    _, scomps = labelled(solid, min_area=4)
    # a leftover solid island that is palette-coloured and no bigger than a few cells is
    # part of the checkerboard, not part of the artwork
    drop = np.zeros_like(solid)
    cap = max(4.0, (cell * 2.6) ** 2)
    for area, yy, xx in scomps:
        mean = a[yy, xx].mean(axis=0)
        d = np.abs(mean - pal).max(axis=1).min()
        if d <= tol * 0.9 and area <= cap:
            drop[yy, xx] = True
    solid &= ~drop
    solid = clean(solid)
    alpha = Image.fromarray((solid * 255).astype(np.uint8))
    if shrink:
        alpha = alpha.filter(ImageFilter.MinFilter(2 * shrink + 1))
    alpha = alpha.filter(ImageFilter.GaussianBlur(feather))
    if despeckle > 1:
        img = img.filter(ImageFilter.MedianFilter(int(despeckle) | 1))
    out = img.copy()
    out.putalpha(alpha)
    kept = 0
    if trim > 0:
        out, kept = trim_islands(out, frac=trim)
    bbox = alpha.getbbox()
    info = {"palette": pal.round(0).tolist(), "cut": float(mask.mean()),
            "bbox": bbox, "cell": cell, "dropped": int(drop.sum()), "kept": kept}
    return out.crop(bbox) if bbox else out, info