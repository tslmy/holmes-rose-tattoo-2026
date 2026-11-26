#!/usr/bin/env python3
"""Sweep exit zones of warped rooms: how much of each exit's screen rectangle
still hits the exit once the mouse goes through the room warp (LMY-104).

warp_exit_sweep.py PACK_DIR [SCENE...]   (game data in ./scummvm)

For each exit, `raw` is the share of the exit's own rectangle (where the 1996
game takes the click) whose warped mouse point lands in the exit; `pic` is the
area of the exit drawn through the warp, relative to the rectangle. A low
`raw` means clicks where the original exit was miss it with the pack.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import playtest_ui_suite as u  # noqa: E402


def forward_map(geom: dict):
    w = geom["warp"]
    step, cols, rows = w["grid_step"], w["cols"], w["rows"]
    pts = np.asarray(w["points"], dtype=np.float64).reshape(rows, cols, 2)

    def fwd(x, y):
        c = np.clip(x / step, 0, cols - 1 - 1e-6)
        r = np.clip(y / step, 0, rows - 1 - 1e-6)
        c0, r0 = np.floor(c).astype(int), np.floor(r).astype(int)
        uu, vv = (c - c0)[..., None], (r - r0)[..., None]
        tl, tr = pts[r0, c0], pts[r0, c0 + 1]
        bl, br = pts[r0 + 1, c0], pts[r0 + 1, c0 + 1]
        return (1 - vv) * ((1 - uu) * tl + uu * tr) + vv * ((1 - uu) * bl + uu * br)

    return fwd


def sweep(pack: Path, scene: int):
    gpath = pack / f"scene_{scene:03d}" / "geometry.json"
    if not gpath.exists():
        return None
    geom = json.loads(gpath.read_text())
    rw, rh = geom["room_size"]
    fwd = forward_map(geom)
    lay = u.room_layout(Path("scummvm") / f"RES{scene:02d}.RRM")
    out = []
    for e in lay["exits"]:
        x0, y0, x1, y1 = e["rect"]
        x1, y1 = min(x1, rw - 1), min(y1, rh - 1)
        if x1 <= x0 or y1 <= y0:
            continue
        # Picture-space region of the exit: forward-map a 0.5 px logic grid.
        ys, xs = np.mgrid[y0:y1:0.5, x0:x1:0.5]
        p = fwd(xs, ys)
        px = np.clip(np.round(p[..., 0]).astype(int), 0, rw - 1)
        py = np.clip(np.round(p[..., 1]).astype(int), 0, rh - 1)
        mask = np.zeros((rh, rw), bool)
        mask[py, px] = True
        area = (x1 - x0) * (y1 - y0)
        raw = mask[y0:y1, x0:x1].mean()
        out.append((e["rect"], e["scene"], raw, mask.sum() / area))
    return out


def main(argv):
    pack = Path(argv[0])
    scenes = [int(s) for s in argv[1:]] or sorted(
        int(p.parent.name[6:]) for p in pack.glob("scene_*/geometry.json"))
    for s in scenes:
        res = sweep(pack, s)
        if res is None:
            continue
        for rect, dest, raw, pic in res:
            flag = "  LOW" if raw < 0.9 else ""
            print(f"scene {s:3d} exit {rect} -> {dest}: raw {raw:.2f} pic {pic:.2f}{flag}")


if __name__ == "__main__":
    main(sys.argv[1:])
