"""Remove the baked-in transparency checkerboard by modelling its grid.

Every raw asset carries a fake transparency checkerboard painted as pixels and then
re-saved (JPEG/WebP): noisy, blurred at the seams, off an integer period. Colour keys,
frequency notches and single-cell colour lookups all fail on it. This module instead

  1. fits the grid phase (cell size + x/y offset) from the four image corners, where the
     background is guaranteed to be visible;
  2. turns the image into checker CELLS and takes each cell's inner-region median;
  3. keeps only cells whose median matches the palette colour the cell's PARITY predicts,
     and only where at least 7 of the 9 cells around it agree — a flat artwork region
     (a white apron, a dark frame) matches one palette colour but never the alternation,
     so it survives;
  4. punches pixels that lie on the colour SEGMENT between the two palette colours, which
     also swallows the blurred seam lines instead of leaving a grid of holes.
"""
from __future__ import annotations

from collections import deque

import numpy as np


def _sq(n: int, cell: float, offset: float) -> np.ndarray:
    idx = np.arange(n, dtype=np.float64)
    return ((np.floor((idx - offset) / cell) % 2) * 2.0 - 1.0)


def _blur1d(a: np.ndarray, sigma: float) -> np.ndarray:
    if sigma <= 0.01:
        return a
    r = max(1, int(np.ceil(sigma * 3)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    out = np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 0, a)
    return np.apply_along_axis(lambda m: np.convolve(m, k, mode="same"), 1, out)


def model_shape(h: int, w: int, cell: float, ox: float, oy: float, sigma: float) -> np.ndarray:
    return _blur1d(np.outer(_sq(h, cell, oy), _sq(w, cell, ox)), sigma)


def _corner_mask(h: int, w: int, b: int = 60) -> np.ndarray:
    m = np.zeros((h, w), dtype=bool)
    m[:b, :b] = m[:b, -b:] = m[-b:, :b] = m[-b:, -b:] = True
    return m


def detect_cell(img: np.ndarray, size: int = 192) -> float:
    """Rough checker cell size from the corner blocks' dominant spectral peak."""
    h, w = img.shape[:2]
    lum = img.mean(axis=-1)
    cells = []
    for y0, x0 in ((0, 0), (0, w - size), (h - size, 0), (h - size, w - size)):
        reg = lum[y0:y0 + size, x0:x0 + size]
        reg = reg - reg.mean()
        f = np.abs(np.fft.rfft2(reg))
        f[0, 0] = 0
        f[:, :3] = 0
        yy, xx = np.unravel_index(np.argmax(f), f.shape)
        if yy == 0 or xx == 0:
            continue
        cells.append((size / yy) / 2.0)      # period -> cell
        cells.append((size / xx) / 2.0)
    if not cells:
        return 16.0
    return float(np.median(cells))


def fit_phase(img: np.ndarray, cell_hint: float | None = None, band: int = 56) -> dict:
    """Fit cell size, grid phase and seam blur from a few corner blocks."""
    h, w = img.shape[:2]
    if cell_hint is None:
        cell_hint = detect_cell(img)
    print(f"  cell hint {cell_hint:.2f}")
    blocks = [(0, 0), (0, w - band), (h - band, 0), (h - band, w - band)]
    subs = [img[y:y + band, x:x + band] for y, x in blocks]
    best = None
    for cell in np.arange(max(5.0, cell_hint - 2.6), cell_hint + 2.61, 0.1):
        for sigma in (0.5, 0.9, 1.3):
            sy = _sq(h, cell, 0.0)
            for ox in np.arange(0.0, cell, max(0.75, cell / 6)):
                sx = _sq(w, cell, ox)
                for oy in np.arange(0.0, cell, max(0.75, cell / 6)):
                    sy = _sq(h, cell, oy)
                    resids = []
                    for (y0, x0), sub in zip(blocks, subs):
                        ys = slice(max(0, y0 - 4), min(h, y0 + band + 4))
                        xs = slice(max(0, x0 - 4), min(w, x0 + band + 4))
                        shape = _blur1d(np.outer(sy[ys], sx[xs]), sigma)
                        shape = shape[y0 - ys.start: y0 - ys.start + band,
                                      x0 - xs.start: x0 - xs.start + band]
                        sh = shape.reshape(-1)
                        var = sh.var()
                        if var < 0.05:
                            continue
                        px = sub.reshape(-1, 3)
                        mp = px.mean(axis=0)
                        amp = ((px - mp) * (sh - sh.mean())[:, None]).mean(axis=0) / var
                        if np.abs(amp).max() < 3.0:
                            continue
                        pred = mp[None, :] + amp[None, :] * (sh - sh.mean())[:, None]
                        resids.append(np.abs(px - pred).max(axis=-1))
                    if not resids:
                        continue
                    score = float(np.median(np.concatenate(resids)))
                    if best is None or score < best["score"]:
                        best = {"score": score, "cell": float(cell), "sigma": sigma,
                                "ox": float(ox), "oy": float(oy)}
    if best is None:
        raise RuntimeError("checker grid not found")
    # refit the colour model over the whole border band with the winning geometry
    cell, sigma, ox, oy = best["cell"], best["sigma"], best["ox"], best["oy"]
    shape = model_shape(h, w, cell, ox, oy, sigma)
    sel = _corner_mask(h, w, band)
    px = img[sel].reshape(-1, 3)
    sh = shape[sel]
    mp = px.mean(axis=0)
    amp = ((px - mp) * (sh - sh.mean())[:, None]).mean(axis=0) / sh.var()
    best["A"] = mp
    best["B"] = amp
    return best


def cell_index(n: int, cell: float, offset: float) -> np.ndarray:
    return np.floor((np.arange(n, dtype=np.float64) - offset) / cell).astype(np.int64)


def analyse_cells(img: np.ndarray, fit: dict, inner: float = 0.6) -> dict:
    """Per-cell medians and parities for the fitted grid."""
    h, w = img.shape[:2]
    cell = fit["cell"]
    cx = cell_index(w, cell, fit["ox"])
    cy = cell_index(h, cell, fit["oy"])
    ix = np.searchsorted(cx, np.unique(cx))
    ux = np.unique(cx)
    uy = np.unique(cy)
    nx, ny = len(ux), len(uy)
    med = np.zeros((ny, nx, 3))
    rad = max(1, int(round(cell * inner / 2)))
    for j, vx in enumerate(ux):
        cols = np.where(cx == vx)[0]
        cols = cols[rad: len(cols) - rad] if len(cols) > 2 * rad else cols
        for i, vy in enumerate(uy):
            rows = np.where(cy == vy)[0]
            rows = rows[rad: len(rows) - rad] if len(rows) > 2 * rad else rows
            if len(rows) == 0 or len(cols) == 0:
                med[i, j] = fit["A"]
                continue
            med[i, j] = np.median(img[np.ix_(rows, cols)].reshape(-1, 3), axis=0)
    par = (np.add.outer(uy % 2, ux % 2) % 2).astype(np.int8)
    return {"ux": ux, "uy": uy, "med": med, "par": par, "cx": cx, "cy": cy}


def palette(cells: dict) -> np.ndarray:
    """Two palette colours, from cells that are near a corner (guaranteed background)."""
    med, par = cells["med"], cells["par"]
    ny, nx = par.shape
    out = []
    for p in (0, 1):
        cand = med[(par == p)]
        if cand.size == 0:
            raise RuntimeError("empty palette group")
        # robust: take the component with the most cells (background dominates each parity)
        centre = np.median(cand, axis=0)
        d = np.abs(cand - centre).max(axis=-1)
        keep = cand[d <= np.percentile(d, 35)]
        out.append(np.median(keep, axis=0))
    lo, hi = sorted(out, key=lambda c: float(c.mean()))
    return np.array([lo, hi])


def background_mask(img: np.ndarray, fit: dict, cells: dict, pal: np.ndarray,
                    cell_tol: float = 13.0, pix_tol: float = 14.0,
                    need_agree: int = 7) -> np.ndarray:
    med, par = cells["med"], cells["par"]
    ny, nx = par.shape
    # cell matches the palette colour its parity predicts
    ok = np.zeros((ny, nx), dtype=bool)
    for p in (0, 1):
        d = np.abs(med - pal[p]).max(axis=-1)
        ok |= (par == p) & (d <= cell_tol)
    # neighbourhood agreement: 7 of the 9 cells must be checker
    nb = np.zeros((ny, nx), dtype=np.int8)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nb += np.roll(np.roll(ok, dy, axis=0), dx, axis=1).astype(np.int8)
    good = ok & (nb >= need_agree)

    # pixel level: distance to the SEGMENT between the two palette colours
    seg = pal[1] - pal[0]
    denom = float(seg @ seg) or 1.0
    flat = img.reshape(-1, 3)
    t = np.clip(((flat - pal[0]) @ seg) / denom, 0.0, 1.0)
    proj = pal[0][None, :] + t[:, None] * seg[None, :]
    dist = np.abs(flat - proj).max(axis=1).reshape(img.shape[:2])
    mask = (dist <= pix_tol) & good[cells["cy"]][:, cells["cx"]]
    return mask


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