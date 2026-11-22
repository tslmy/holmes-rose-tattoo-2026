#!/usr/bin/env python3
"""Redraw the London map (MAP.VGS, 1280x960 at 1x) in overlapping tiles on the image server.

Each tile of the de-dithered 1996 map is redrawn by the background backend at ~1 MP with a prompt that keeps
every street, the river, bridges and landmarks in place. Each result is colour-matched to its own source
tile (Lab mean/spread), so neighbouring tiles do not drift apart, then the tiles are blended with feathered
seams (tools/remaster/maptiles.py) into a 2x frame for the pack (sprites/map_vgs/frame_000@2x.png).

  uv run --inexact python tools/redraw_rosetattoo_map.py --out-dir work/map --seed 47

Writes <out-dir>/tiles/tile_NN.png, <out-dir>/frame_000@2x.png and <out-dir>/map.json. Game-derived: keep
it out of git.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from remaster import dedither, imagegen, maptiles  # noqa: E402
from remaster.config import load_config  # noqa: E402

PROMPT = ("Redraw this part of an illustrated bird's-eye map of Victorian London as a detailed, photoreal aerial "
          "photograph of the same city in the 1890s: slate and brick roofs, chimneys, cobbled streets, trees, the "
          "Thames with its bridges and boats. Keep every street, the river, every bridge, park, railway and "
          "landmark building exactly where it is, at the same size and from the same viewpoint; change nothing in "
          "the layout. Remove the thin grey horizontal haze streaks and the pixel dither. No text, no labels, "
          "no people in the foreground, no new buildings.")


def match_colour(tile: np.ndarray, source: np.ndarray) -> np.ndarray:
    """Match the tile's Lab mean and spread per channel to the source tile's (same size)."""
    import cv2

    t = cv2.cvtColor(tile.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
    s = cv2.cvtColor(source.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
    for c in range(3):
        tm, ts = t[..., c].mean(), t[..., c].std()
        sm, ss = s[..., c].mean(), s[..., c].std()
        # keep most of the redraw's own contrast in lightness (it is sharper than the source)
        spread = ss / max(ts, 1e-6) if c else 0.5 + 0.5 * ss / max(ts, 1e-6)
        t[..., c] = (t[..., c] - tm) * spread + sm
    rgb = cv2.cvtColor(t, cv2.COLOR_LAB2RGB)
    return np.clip(rgb * 255.0 + 0.5, 0, 255)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=ROOT / "extracted/sprites/map_vgs/frame_000.png")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--backend", default="remote-flux2-klein-9b")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--rows", type=int, default=3)
    ap.add_argument("--overlap", type=int, default=32, help="1x px each interior side is extended by")
    ap.add_argument("--seed", type=int, default=47)
    ap.add_argument("--megapixels", type=float, default=1.0)
    args = ap.parse_args()

    cfg = load_config(ROOT / "remaster.toml")
    src = Image.open(args.source).convert("RGB")
    W, H = src.size
    clean = dedither.dedither_image(src)
    up = clean.resize((2 * W, 2 * H), Image.LANCZOS)
    tiles_dir = args.out_dir / "tiles"
    tiles_dir.mkdir(parents=True, exist_ok=True)
    boxes = maptiles.tile_boxes(W, H, args.cols, args.rows, args.overlap)
    boxes2 = [tuple(2 * v for v in b) for b in boxes]
    tiles, records = [], []
    for n, (x0, y0, x1, y1) in enumerate(boxes2):
        crop = up.crop((x0, y0, x1, y1))
        size = imagegen.gen_size(crop.width, crop.height, args.megapixels)
        inp = tiles_dir / f"input_{n:02d}.png"
        crop.resize(size, Image.LANCZOS).save(inp)
        out = tiles_dir / f"raw_{n:02d}.png"
        t0 = time.time()
        if not out.is_file():
            imagegen.generate(cfg, args.backend, prompt=PROMPT, images=[inp], size=size, seed=args.seed + n,
                              out=out, level="L2", log_dir=tiles_dir)
        raw = Image.open(out).convert("RGB").resize(crop.size, Image.LANCZOS)
        matched = match_colour(np.asarray(raw), np.asarray(crop))
        Image.fromarray(matched.astype(np.uint8)).save(tiles_dir / f"tile_{n:02d}.png")
        tiles.append(matched)
        records.append({"tile": n, "box_2x": [x0, y0, x1, y1], "gen_size": list(size),
                        "seconds": round(time.time() - t0, 1)})
        print(f"tile {n + 1}/{len(boxes2)} {size} {records[-1]['seconds']}s", flush=True)
    frame = maptiles.blend_tiles(tiles, boxes2, (2 * W, 2 * H))
    Image.fromarray(frame).convert("RGBA").save(args.out_dir / "frame_000@2x.png")
    (args.out_dir / "map.json").write_text(json.dumps({"source": str(args.source), "backend": args.backend,
                                                       "seed": args.seed, "prompt": PROMPT, "tiles": records},
                                                      indent=1), encoding="utf-8")
    print(args.out_dir / "frame_000@2x.png")


if __name__ == "__main__":
    main()
