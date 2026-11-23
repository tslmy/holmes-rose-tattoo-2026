#!/usr/bin/env python3
"""Count redrawn hero frames that carry a pale grey ghost (matte / shadow) in their own alpha.

The Phase 3 hero frames use `alpha: own`, so any opaque pixel in the PNG is drawn. A pale,
unsaturated region in the lower half of a dark-suited hero is a leftover of the generation
background or a cast shadow. Heuristic: opaque pixels (alpha > 128) in the bottom 55% with
saturation < 0.15 and value 0.45-0.9, as a share of opaque pixels there.
Usage: sprite_halo_audit.py PACK RESOURCE [RESOURCE...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

pack = Path(sys.argv[1])
for res in sys.argv[2:]:
    flagged, total = [], 0
    for f in sorted((pack / "sprites" / res).glob("frame_*@2x.png")):
        im = np.array(Image.open(f).convert("RGBA")).astype(np.float32) / 255
        h = im.shape[0]
        sub = im[int(h * 0.45):]
        op = sub[..., 3] > 0.5
        if op.sum() < 200:
            continue
        rgb = sub[..., :3]
        mx, mn = rgb.max(-1), rgb.min(-1)
        sat = (mx - mn) / np.maximum(mx, 1e-3)
        pale = op & (sat < 0.15) & (mx > 0.45) & (mx < 0.9)
        share = pale.sum() / op.sum()
        total += 1
        if share > 0.04:
            flagged.append((f.name, round(float(share), 3)))
    print(res, "frames", total, "flagged", len(flagged), flagged[:12])
