"""Compare a preview (or design) against a real screenshot, block by block.

    python tools/compare_preview.py --preview assets/_debug/preview_1282x821.png \
                                    --shot   path/to/real_1282x821.png

Checks (mirrors the acceptance criteria):
  * 16x10 block mean-brightness: every block >= --min-ratio of the reference
    (blocks darker than --floor in the reference are ignored as noise).
  * vertical-stripe scan: 26px-period ripple in the dark right band must be gone
    (reports adjacent-column mean delta and the 26px-period amplitude).
  * optional WCAG text contrast over --text-region x,y,w,h.

Exit code 0 = all pass, 1 = at least one failure.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def luma(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def rel_lum(rgb: np.ndarray) -> np.ndarray:
    c = rgb / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def block_means(gray: np.ndarray, cols: int, rows: int) -> np.ndarray:
    h, w = gray.shape
    out = np.zeros((rows, cols), dtype=np.float32)
    for r in range(rows):
        y0, y1 = round(r * h / rows), round((r + 1) * h / rows)
        for c in range(cols):
            x0, x1 = round(c * w / cols), round((c + 1) * w / cols)
            out[r, c] = gray[y0:y1, x0:x1].mean()
    return out


def stripe_report(gray: np.ndarray) -> dict:
    """Measure 26px-period vertical ripple in the dark right band.

    Raw adjacent-column delta also rises on genuine art texture, so the real test
    is *periodic dominance*: how much of the detrended column profile is a clean
    26px cosine (a stripe) versus broadband texture. A stripe dominates (>0.5);
    texture does not. Also reports the adjacent-col delta of the flattest dark
    block, which is what the "flat dead band" complaint was about.
    """
    h, w = gray.shape
    band = gray[int(0.2 * h):int(0.8 * h), int(0.55 * w):int(0.95 * w)]
    col = band.mean(axis=0).astype(np.float64)

    # detrend with a moving average longer than the 26px period
    k = 41
    pad = np.pad(col, k // 2, mode="edge")
    smooth = np.convolve(pad, np.ones(k) / k, mode="valid")
    resid = col - smooth
    t = np.arange(resid.size)
    basis = np.stack([np.cos(2 * np.pi * t / 26.0), np.sin(2 * np.pi * t / 26.0)], 1)
    coef, *_ = np.linalg.lstsq(basis, resid, rcond=None)
    amp = float(np.hypot(*coef))
    dominance = float(amp / max(resid.std(), 1e-6))
    adj = float(np.abs(np.diff(col)).mean())

    # flattest dark block: 48px columns, lowest local std, mean < 60
    best = None
    for x0 in range(0, band.shape[1] - 48, 16):
        blk = band[:, x0:x0 + 48]
        cm = blk.mean(axis=0)
        if blk.mean() < 60:
            s = float(np.abs(np.diff(cm)).mean())
            if best is None or s < best:
                best = s
    dark_adj = round(best, 3) if best is not None else adj
    return {"adjacent_col_delta": adj, "period26_amp": amp,
            "period26_dominance": dominance, "dark_block_adjacent": dark_adj}



def contrast_in(rgb: np.ndarray, x: int, y: int, w: int, h: int) -> float:
    reg = rel_lum(rgb[y:y + h, x:x + w].reshape(-1, 3))
    bg = np.percentile(reg, 10)
    fg = np.percentile(reg, 95)
    return float((fg + 0.05) / (bg + 0.05))


def load(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", required=True, help="reference (design/preview) png")
    ap.add_argument("--shot", required=True, help="real screenshot png")
    ap.add_argument("--cols", type=int, default=16)
    ap.add_argument("--rows", type=int, default=10)
    ap.add_argument("--min-ratio", type=float, default=0.85)
    ap.add_argument("--floor", type=float, default=6.0)
    ap.add_argument("--text-region", default="", help="x,y,w,h for WCAG contrast")
    ap.add_argument("--min-contrast", type=float, default=4.5)
    ap.add_argument("--ignore-edge", type=int, default=0,
                    help="skip N leftmost/rightmost blocks in the PASS/FAIL verdict "
                         "(UI chrome sits there; still shown in the table)")
    a = ap.parse_args()

    ref_p, shot_p = Path(a.preview), Path(a.shot)
    ref = load(ref_p)
    shot = load(shot_p)
    if ref.shape[:2] != shot.shape[:2]:
        print(f"! size differs: preview {ref.shape[1]}x{ref.shape[0]} vs shot "
              f"{shot.shape[1]}x{shot.shape[0]} — resizing shot to preview size")
        shot = np.asarray(Image.fromarray(shot.astype(np.uint8)).resize(
            (ref.shape[1], ref.shape[0]), Image.LANCZOS), dtype=np.float32)

    rbg, sbg = block_means(luma(ref), a.cols, a.rows), block_means(luma(shot), a.cols, a.rows)
    fails = []
    worst = (9.9, 0, 0)
    print(f"block brightness  ref={ref_p.name}  shot={shot_p.name}  "
          f"grid={a.cols}x{a.rows}  min_ratio={a.min_ratio}")
    print("  row  " + "".join(f"{c:>6d}" for c in range(a.cols)))
    for r in range(a.rows):
        cells = []
        for c in range(a.cols):
            d, s = float(rbg[r, c]), float(sbg[r, c])
            if d >= a.floor:
                ratio = s / d
                interior = (c >= a.ignore_edge) and (c < a.cols - a.ignore_edge)
                if interior and ratio < worst[0]:
                    worst = (ratio, r, c)
                cell = f"{ratio:6.2f}"
                if ratio < a.min_ratio:
                    cell = f" {ratio:5.2f}*"
                    if interior:
                        fails.append((r, c, d, s, ratio))
            else:
                cell = "     ."
            cells.append(cell)
        print(f"{r:5d} " + "".join(cells))
    print(f"  (* = below {a.min_ratio:.2f}; '.' = reference block below floor {a.floor:g})")
    print(f"  worst block: r{worst[1]}c{worst[2]} ratio={worst[0]:.3f}")

    st = stripe_report(luma(shot))
    stripe_ok = st["period26_dominance"] < 0.5 and st["dark_block_adjacent"] < 1.5
    print(f"stripe scan: dominance={st['period26_dominance']:.2f} "
          f"amp={st['period26_amp']:.2f} dark_block_adjacent={st['dark_block_adjacent']:.2f} "
          f"(whole-band adjacent={st['adjacent_col_delta']:.2f}) "
          f"-> {'OK' if stripe_ok else 'STRIPES'}")

    contrast_ok = True
    if a.text_region:
        x, y, w, h = (int(v) for v in a.text_region.split(","))
        cr = contrast_in(shot, x, y, w, h)
        contrast_ok = cr >= a.min_contrast
        print(f"text contrast in {x},{y},{w},{h}: {cr:.2f}:1 "
              f"({'OK' if contrast_ok else 'LOW'} vs {a.min_contrast})")

    ok = not fails and stripe_ok and contrast_ok and worst[0] >= a.min_ratio
    print(f"\nRESULT: {'PASS' if ok else 'FAIL'}"
          f"  (blocks_below={len(fails)}, stripes={'ok' if stripe_ok else 'bad'})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
