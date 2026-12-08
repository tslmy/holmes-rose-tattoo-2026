"""Re-matte redrawn hero walk frames (Phase 3, LMY-89).

The hero frames' alpha came from GrabCut seeded by the 1996 silhouette. Where the redrawn figure is
narrower than that silhouette, GrabCut kept studio grey inside the alpha, and with `alpha: own` the engine
draws it: a pale ghost beside the legs (39 of 95 Watson frames, 7 of 95 Holmes frames by
the former tools/sprite_halo_audit.py, now `halo_share` below). Colour or flood rules cannot fix it from the final PNGs (Holmes's grey coat
matches the studio grey). Here GrabCut is rerun on the stored full canvas redraw with better seeds:

  sure background   pixels far (> far_px) from the 1996 silhouette
  probable bg       pixels near the silhouette whose colour is close to the local studio grey
  sure foreground   pixels inside the silhouette clearly unlike the studio grey
  probable fg       the rest near the silhouette

and the largest connected figure is kept. Frames are then mapped back onto the 2x sprite canvas as the
hero-walks stage does. Measured on the halo heuristic before and after (`halo_share`).

    python -m remaster.rematte [--characters holmes watson] [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .config import Config, load_config
from .stages import baseline, hero_walks, sprite_test


def regrabcut(rgb: np.ndarray, seed: np.ndarray, *, far_px: int = 20, sigma: float = 25.0,
              fg_diff: float = 45.0, bg_diff: float = 14.0, iters: int = 5) -> np.ndarray:
    """Foreground mask of a figure on the studio-grey canvas, seeded by the original silhouette `seed`."""
    rgb8 = rgb.astype(np.uint8)
    f = rgb.astype(np.float32)
    far = cv2.dilate(seed.astype(np.uint8), np.ones((2 * far_px + 1,) * 2, np.uint8)) == 0
    w = cv2.GaussianBlur(far.astype(np.float32), (0, 0), sigma)
    bg = cv2.GaussianBlur(f * far[..., None], (0, 0), sigma) / np.maximum(w[..., None], 1e-3)
    diff = np.abs(f - bg).max(2)
    near = cv2.dilate(seed.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    mask = np.full(seed.shape, cv2.GC_PR_FGD, np.uint8)
    mask[~near] = cv2.GC_PR_BGD
    mask[far] = cv2.GC_BGD
    mask[near & (diff < bg_diff)] = cv2.GC_PR_BGD
    mask[near & (diff > fg_diff) & seed] = cv2.GC_FGD
    bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(rgb8, mask, None, bgm, fgm, iters, cv2.GC_INIT_WITH_MASK)
    fg = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), connectivity=8)
    if n > 2:
        keep = np.zeros(n, bool)
        keep[st[1:, cv2.CC_STAT_AREA].argmax() + 1] = True
        fg = keep[lab]
    return fg


def halo_share(rgba: np.ndarray) -> float:
    """The former tools/sprite_halo_audit.py's heuristic: pale unsaturated opaque pixels in the bottom 55%, as a share of
    the opaque pixels there (a frame is flagged above 0.04)."""
    im = rgba.astype(np.float32) / 255
    sub = im[int(im.shape[0] * 0.45):]
    op = sub[..., 3] > 0.5
    if op.sum() < 200:
        return 0.0
    rgb = sub[..., :3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    pale = op & (sat < 0.15) & (mx > 0.45) & (mx < 0.9)
    return round(float(pale.sum() / op.sum()), 4)


def rematte_frame_2x(frame: np.ndarray, seed: np.ndarray, pad: int = 48) -> np.ndarray:
    """Fallback when the stored canvas is not this frame's redraw (Watson's iteration-1 cycles were
    overwritten by the iteration-2 rerun): put the 2x frame on studio grey with a margin and re-seed."""
    h, w = frame.shape[:2]
    canvas = np.full((h + 2 * pad, w + 2 * pad, 3), 128, np.uint8)
    a = frame[..., 3:4].astype(np.float32) / 255
    canvas[pad:pad + h, pad:pad + w] = (frame[..., :3] * a + 128 * (1 - a)).astype(np.uint8)
    sd = np.zeros(canvas.shape[:2], bool)
    sd[pad:pad + h, pad:pad + w] = seed
    return regrabcut(canvas, sd)[pad:pad + h, pad:pad + w]


def rematte_character(cfg: Config, character: str, *, dry_run: bool = False) -> dict:
    hw = hero_walks.settings(cfg)
    spec = sprite_test.settings(cfg)["characters"][character]
    res = spec["resource"].lower().replace(".", "_")
    size = tuple(spec.get("frame_size", [384, 768]))
    out_dir = hero_walks.out_root(cfg) / res
    report = {"resource": res, "frames": {}}
    for first, last, _loop in hw.get("cycles", []):
        frames_dir = hero_walks.job_dir(cfg, character, f"{int(first):03d}-{int(last):03d}") / "frames"
        for i in range(int(first), int(last) + 1):
            rgb = np.asarray(Image.open(frames_dir / f"{i:03d}.png").convert("RGB").resize(size, Image.LANCZOS))
            seed = np.asarray(Image.open(frames_dir / f"{i:03d}_seed_alpha.png")) > 127
            base = Image.open(baseline.out_root(cfg) / "sprites" / res / f"frame_{i:03d}.png").convert("RGBA")
            _, (x, y, fw, fh) = sprite_test.fit_canvas(base, size)
            path = out_dir / f"frame_{i:03d}@2x.png"
            old = np.asarray(Image.open(path).convert("RGBA"))
            # does the stored canvas hold this frame's redraw? compare inside the current alpha
            mapped = np.asarray(Image.fromarray(rgb).crop((x, y, x + fw, y + fh)).resize(base.size, Image.LANCZOS))
            inside = old[..., 3] > 200
            same = inside.any() and float(np.abs(mapped.astype(int) - old[..., :3].astype(int))[inside].mean()) < 8
            if same:
                fg = regrabcut(rgb, seed)
                alpha = cv2.GaussianBlur(fg.astype(np.float32) * 255, (0, 0), 0.7)   # one-pixel soft edge
                canvas = Image.fromarray(np.dstack([rgb, alpha.clip(0, 255).astype(np.uint8)]), "RGBA")
                new = canvas.crop((x, y, x + fw, y + fh)).resize(base.size, Image.LANCZOS)
            else:
                seed2x = np.asarray(base.getchannel("A")) > 127
                fg = rematte_frame_2x(old, seed2x)
                alpha = cv2.GaussianBlur(fg.astype(np.float32) * 255, (0, 0), 0.7)
                new = Image.fromarray(np.dstack([old[..., :3], alpha.clip(0, 255).astype(np.uint8)]), "RGBA")
            new_a = np.asarray(new)
            report["frames"][i] = {"halo_before": halo_share(old), "halo_after": halo_share(new_a),
                                   "opaque_before": int((old[..., 3] > 127).sum()),
                                   "opaque_after": int((new_a[..., 3] > 127).sum()),
                                   "source": "canvas" if same else "frame-2x"}
            if not dry_run:
                new.save(path)
    h0 = [f["halo_before"] for f in report["frames"].values()]
    h1 = [f["halo_after"] for f in report["frames"].values()]
    report["flagged_before"] = sum(h > 0.04 for h in h0)
    report["flagged_after"] = sum(h > 0.04 for h in h1)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--characters", nargs="+", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args(argv)
    cfg = load_config()
    chars = args.characters or hero_walks.settings(cfg).get("characters", [])
    reports = {}
    for c in chars:
        res = sprite_test.settings(cfg)["characters"][c]["resource"].lower().replace(".", "_")
        keep = hero_walks.out_root(cfg) / f"{res}-pre-rematte"
        if not args.dry_run and not keep.exists():
            shutil.copytree(hero_walks.out_root(cfg) / res, keep)    # the frames before re-matting
        r = rematte_character(cfg, c, dry_run=args.dry_run)
        reports[c] = r
        print(c, r["resource"], "flagged before", r["flagged_before"], "after", r["flagged_after"])
    if args.report:
        args.report.write_text(json.dumps(reports, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
